import os
import shutil
import tempfile
import unittest

from services import data_manager


class DataManagerTests(unittest.TestCase):
    def test_guardar_perfil_usa_la_ruta_del_proyecto(self):
        repo_root = os.path.dirname(os.path.dirname(__file__))
        perfil_path = os.path.join(repo_root, "perfil_usuario.json")
        if os.path.exists(perfil_path):
            os.remove(perfil_path)

        with tempfile.TemporaryDirectory() as tmpdir:
            original_cwd = os.getcwd()
            os.chdir(tmpdir)
            try:
                data_manager.guardar_perfil({"preferencias_curaduria": {"temas_clave": ["prueba"]}})
            finally:
                os.chdir(original_cwd)

        self.assertTrue(os.path.exists(perfil_path))
        with open(perfil_path, "r", encoding="utf-8") as fh:
            contenido = fh.read()
        self.assertIn("prueba", contenido)

        if os.path.exists(perfil_path):
            os.remove(perfil_path)


if __name__ == "__main__":
    unittest.main()
