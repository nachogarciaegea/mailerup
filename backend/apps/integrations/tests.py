from django.test import SimpleTestCase

from apps.integrations.html_text import html_a_texto


class HtmlATextoTests(SimpleTestCase):
    """La parte text/plain debe parecerse al HTML (evita MPART_ALT_DIFF)."""

    def test_extrae_el_texto_visible(self):
        html = '<p>Hola <strong>mundo</strong></p>'
        self.assertEqual(html_a_texto(html), 'Hola mundo')

    def test_convierte_saltos_y_parrafos_en_lineas(self):
        html = '<p>Primera</p><p>Segunda<br>Tercera</p>'
        self.assertEqual(html_a_texto(html), 'Primera\n\nSegunda\nTercera')

    def test_marca_los_elementos_de_lista(self):
        html = '<ul><li>uno</li><li>dos</li></ul>'
        self.assertEqual(html_a_texto(html), '- uno\n- dos')

    def test_descarta_script_y_style(self):
        html = '<style>p{color:red}</style><script>alert(1)</script><p>Visible</p>'
        self.assertEqual(html_a_texto(html), 'Visible')

    def test_decodifica_entidades_y_espacios_duros(self):
        html = '<p>Precio: 10&nbsp;&euro; &amp; env&iacute;o</p>'
        self.assertEqual(html_a_texto(html), 'Precio: 10 € & envío')

    def test_html_vacio_devuelve_aviso(self):
        self.assertEqual(html_a_texto(''), 'Ver este correo en formato HTML.')
        self.assertEqual(html_a_texto(None), 'Ver este correo en formato HTML.')

    def test_html_sin_texto_visible_devuelve_aviso(self):
        html = '<div><img src="x.png"></div>'
        self.assertEqual(html_a_texto(html), 'Ver este correo en formato HTML.')

    def test_no_deja_etiquetas_en_la_salida(self):
        html = '<table><tr><td><a href="https://ejemplo.com">Enlace</a></td></tr></table>'
        salida = html_a_texto(html)
        self.assertNotIn('<', salida)
        self.assertIn('Enlace', salida)
