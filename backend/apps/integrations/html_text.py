"""Conversión de HTML a texto plano para la parte ``text/plain`` de los correos.

Los correos se envían como ``multipart/alternative`` (texto + HTML). Si la parte
de texto no guarda relación con el HTML, SpamAssassin aplica la regla
``MPART_ALT_DIFF`` y penaliza la puntuación de entregabilidad, así que conviene
derivar el texto del propio HTML en lugar de enviar una frase fija.
"""
import re
from html import unescape

# Bloques cuyo contenido no forma parte del texto visible del correo.
_BLOQUES_OCULTOS = re.compile(r'(?is)<(script|style|head|title)[^>]*>.*?</\1>')
_SALTOS = re.compile(r'(?i)<br\s*/?>')
# Los párrafos y titulares se separan con una línea en blanco; el resto de
# bloques (filas, elementos de lista) basta con un salto simple.
_CIERRES_PARRAFO = re.compile(r'(?i)</(p|div|h[1-6])>')
_CIERRES_LINEA = re.compile(r'(?i)</(tr|li|table)>')
_INICIO_LI = re.compile(r'(?i)<li[^>]*>')
_ETIQUETAS = re.compile(r'<[^>]+>')
_ESPACIOS = re.compile(r'[ \t]+')
_LINEAS_EN_BLANCO = re.compile(r'\n{3,}')

_TEXTO_POR_DEFECTO = 'Ver este correo en formato HTML.'


def html_a_texto(html):
    """Devuelve una versión en texto plano legible del HTML recibido.

    Conserva la estructura básica (párrafos, saltos y listas) y descarta el
    marcado. Si el HTML viene vacío o no deja texto visible, devuelve un aviso
    genérico para no enviar una parte de texto vacía.
    """
    if not html:
        return _TEXTO_POR_DEFECTO

    texto = _BLOQUES_OCULTOS.sub(' ', html)
    texto = _SALTOS.sub('\n', texto)
    texto = _CIERRES_PARRAFO.sub('\n\n', texto)
    texto = _CIERRES_LINEA.sub('\n', texto)
    texto = _INICIO_LI.sub('- ', texto)
    texto = _ETIQUETAS.sub('', texto)
    texto = unescape(texto)
    # Espacios duros y BOM que los editores WYSIWYG suelen dejar por el camino.
    texto = texto.replace('\xa0', ' ').replace('﻿', '')
    texto = _ESPACIOS.sub(' ', texto)
    texto = '\n'.join(linea.strip() for linea in texto.splitlines())
    texto = _LINEAS_EN_BLANCO.sub('\n\n', texto)
    return texto.strip() or _TEXTO_POR_DEFECTO
