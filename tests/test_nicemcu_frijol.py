#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pruebas de nicemcu-frijol 2.1.0: monitor serial y calibrador.

Correr desde la raiz del repo:
  python3 -m unittest discover -s tests -v
"""
import importlib.util
import io
import json
import os
import sys
import tempfile
import threading
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE_PATH = os.path.join(HERE, "..", "nicemcu-frijol",
                           "nicemcu-frijol.py")
spec = importlib.util.spec_from_file_location("nicemcu_frijol",
                                              MODULE_PATH)
nf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nf)

CORNER_BY_POINT = {point: name for name, point in nf.CORNERS.items()}


class TestTransformaciones(unittest.TestCase):
    def test_las_8_transformaciones_se_deducen_y_corrigen(self):
        probes = [(0.0, 0.0), (1.0, 0.0), (0.25, 0.75), (0.9, 0.1)]
        for actual in nf.all_transforms():
            with self.subTest(actual=actual):
                tl = CORNER_BY_POINT[nf.apply_transform(
                    actual, *nf.CORNERS["superior-izquierda"])]
                tr = CORNER_BY_POINT[nf.apply_transform(
                    actual, *nf.CORNERS["superior-derecha"])]
                deducido = nf.deduce_mapping(tl, tr)
                self.assertEqual(deducido, actual)
                correccion = nf.inverse_transform(deducido)
                for x, y in probes:
                    corregido = nf.apply_transform(
                        correccion, *nf.apply_transform(actual, x, y))
                    self.assertAlmostEqual(corregido[0], x)
                    self.assertAlmostEqual(corregido[1], y)
                self.assertEqual(
                    nf.compose_transforms(correccion, actual),
                    (False, False, False))

    def test_esquinas_imposibles(self):
        # Tocar TL y TR no puede responder en esquinas opuestas.
        with self.assertRaises(ValueError):
            nf.deduce_mapping("superior-izquierda", "inferior-derecha")
        with self.assertRaises(ValueError):
            nf.deduce_mapping("superior-izquierda",
                              "superior-izquierda")
        with self.assertRaises(ValueError):
            nf.normalize_corner("centro")

    def test_alias_de_esquinas(self):
        self.assertEqual(nf.normalize_corner("si"),
                         "superior-izquierda")
        self.assertEqual(nf.normalize_corner("SD"), "superior-derecha")

    def test_correccion_por_rotacion(self):
        correccion = (True, False, True)
        self.assertEqual(
            nf.correction_for_rotation(correccion, 3, 3), correccion)
        for rot in range(4):
            otra = nf.correction_for_rotation(correccion, 3, rot)
            self.assertIn(otra, nf.all_transforms())


class TestPerfil(unittest.TestCase):
    def test_guardar_y_cargar(self):
        profile = nf.build_profile(
            "bruce", 3, "superior-derecha", "inferior-derecha",
            colors_inverted=True, red_blue_swapped=True,
            edge_touch_lost=True)
        self.assertEqual(profile["firmware"], "bruce")
        self.assertEqual(profile["rotacion_base"], 3)
        self.assertFalse(profile["invert_display"])
        self.assertEqual(profile["rgb_order"], "BGR")
        self.assertTrue(profile["clamp_bordes"])
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "config", "pantalla.json")
            saved = nf.save_profile(profile, path)
            self.assertEqual(saved, path)
            self.assertEqual(nf.load_profile(path), profile)
            with open(path, encoding="utf-8") as fh:
                self.assertEqual(json.load(fh)["version"], "2.1.0")

    def test_ruta_respeta_xdg(self):
        old = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = "/tmp/xdg-prueba"
        try:
            self.assertEqual(
                nf.profile_path(),
                "/tmp/xdg-prueba/nicemcu-frijol/pantalla.json")
        finally:
            if old is None:
                del os.environ["XDG_CONFIG_HOME"]
            else:
                os.environ["XDG_CONFIG_HOME"] = old

    def test_exportacion(self):
        profile = nf.build_profile(
            "marauder", 1, "inferior-izquierda", "superior-izquierda",
            colors_inverted=False, red_blue_swapped=False,
            edge_touch_lost=False)
        text = nf.export_profile(profile)
        self.assertIn("interface.cpp", text)
        self.assertIn("const bool swapXY[4]", text)
        self.assertIn("const bool mirrorX[4]", text)
        self.assertIn("const bool mirrorY[4]", text)
        self.assertIn("<-- calibrada", text)
        self.assertIn("cst816_nicemcu.h", text)
        self.assertIn("*sx = (uint16_t)(u * 319.0f + 0.5f);", text)
        self.assertIn("#define TFT_RGB_ORDER TFT_RGB", text)
        self.assertIn("#define TFT_INVERSION_ON", text)
        self.assertIn("no leen este perfil", text)

    def test_cli_calibrate_sin_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "pantalla.json")
            rc = nf.cli(["calibrate", "--firmware", "panel",
                         "--rotation", "0",
                         "--touch-tl", "superior-izquierda",
                         "--touch-tr", "superior-derecha",
                         "--no-inverted", "--no-swap-rb",
                         "--no-edge-loss", "--out", path])
            self.assertEqual(rc, 0)
            profile = nf.load_profile(path)
            self.assertEqual(
                (profile["swap_xy"], profile["mirror_x"],
                 profile["mirror_y"]), (False, False, False))
            self.assertEqual(nf.cli(["calibrate", "--show",
                                     "--out", path]), 0)
            export_path = os.path.join(tmp, "export.txt")
            self.assertEqual(nf.cli(["calibrate", "--export",
                                     export_path, "--out", path]), 0)
            with open(export_path, encoding="utf-8") as fh:
                self.assertIn("Bruce", fh.read())

    def test_claves_sin_manifest(self):
        old_share = nf.SHARE
        nf.SHARE = tempfile.mkdtemp()
        try:
            self.assertEqual(nf.function_keys(),
                             ["marauder", "panel", "bruce"])
        finally:
            nf.SHARE = old_share


class TestMonitorSerial(unittest.TestCase):
    def setUp(self):
        if not hasattr(os, "openpty"):
            self.skipTest("sin pty en esta plataforma")
        self.master, self.slave = os.openpty()
        self.slave_name = os.ttyname(self.slave)

    def tearDown(self):
        os.close(self.master)
        os.close(self.slave)

    def test_baud_invalido(self):
        with self.assertRaises(nf.SerialError):
            nf.SerialPort(self.slave_name, 12345)

    def test_leer_y_escribir_por_pty(self):
        with nf.SerialPort(self.slave_name, 115200) as ser:
            os.write(self.master, b"hola desde la placa\n")
            data = b""
            deadline = time.monotonic() + 2
            while b"\n" not in data and time.monotonic() < deadline:
                data += ser.read(timeout=0.2)
            self.assertEqual(data, b"hola desde la placa\n")

            ser.write_line("help")
            recibido = b""
            deadline = time.monotonic() + 2
            while b"\n" not in recibido and time.monotonic() < deadline:
                chunk = os.read(self.master, 1024)
                recibido += chunk
            self.assertEqual(recibido, b"help\n")

            ser.send_ctrl_c()
            self.assertEqual(os.read(self.master, 1), b"\x03")

    def test_cli_monitor_con_timeout_y_send(self):
        salida = io.TextIOWrapper(io.BytesIO(), encoding="utf-8",
                                  write_through=True)
        resultado = {}

        def correr():
            resultado["rc"] = nf.do_monitor(
                self.slave_name, 115200, send=["help"], timeout=1.5,
                stdin=io.StringIO(""), stdout=salida)

        hilo = threading.Thread(target=correr)
        hilo.start()
        # El comando enviado llega al extremo maestro del pty.
        recibido = b""
        deadline = time.monotonic() + 2
        os.set_blocking(self.master, False)
        while b"help" not in recibido and time.monotonic() < deadline:
            try:
                recibido += os.read(self.master, 1024)
            except BlockingIOError:
                time.sleep(0.05)
        self.assertIn(b"help\n", recibido)
        os.write(self.master, b"respuesta del MCU\n")
        hilo.join(timeout=5)
        self.assertFalse(hilo.is_alive())
        self.assertEqual(resultado["rc"], 0)
        salida.flush()
        self.assertIn("respuesta del MCU",
                      salida.buffer.getvalue().decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
