import unittest

from services.telegram_utils import convertir_markdown_a_html


class TelegramUtilsTests(unittest.TestCase):
    def test_convierte_negritas_y_cursivas_a_html(self):
        texto = "**Oferta** y _recomendación_ con `código`"

        resultado = convertir_markdown_a_html(texto)

        self.assertEqual(resultado, "<b>Oferta</b> y <i>recomendación</i> con <code>código</code>")

    def test_escapa_html_y_preserva_texto_plano(self):
        texto = "<script>hola</script>"

        resultado = convertir_markdown_a_html(texto)

        self.assertEqual(resultado, "&lt;script&gt;hola&lt;/script&gt;")


if __name__ == "__main__":
    unittest.main()
