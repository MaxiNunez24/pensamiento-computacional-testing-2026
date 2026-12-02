"""Revisa que ningún ejercicio pida trabajar con datos que nunca muestra.

    python scripts/revisar-enunciados.py

Por qué existe
--------------
Tres veces pasó lo mismo: el enunciado explicaba muy bien QUÉ había que hacer,
pero no CON QUÉ. El alumno recibía un parámetro llamado `lista_del_dia` o `mes`,
suponía que era una lista, escribía una solución razonable y el test le decía
que no. El problema no era del alumno ni del test: faltaba una línea.

    "Marcar y corregir"        — lista_del_dia era un {dni: estado}
    "Las marcas del mes"       — mes era un diccionario de diccionarios
    "Etapa 5 · Multijugador"   — devolvía una tupla (lista, número)

Qué mira
--------
Un ejercicio queda marcado cuando **los tests arman una estructura compuesta**
—un diccionario con claves de texto, o una lista de listas/tuplas/diccionarios—
y el enunciado **no muestra esa estructura escrita**.

Tiene que aparecer el literal: `{"30111222": "P"}`, `[{...}, {...}]`. **Un bloque
de código no alcanza por sí solo**, porque puede mostrar otra cosa. Eso fue lo
que se escapó en "Buscar con los filtros que vengan": el enunciado tenía un
bloque de código perfecto… que mostraba las LLAMADAS a la función, no los datos
con los que trabajaba. El alumno veía `buscar(alumnos, apellido="Perez")` y
seguía sin saber que cada alumno era un diccionario.

No mira los que traen `datos`, porque esos ya muestran sus valores arriba del
editor, en el recuadro "Esto ya está cargado".

Si alguna vez un ejercicio tiene que quedar sin ejemplo a propósito, se le pone
el comentario `{/* sin-ejemplo */}` adentro del enunciado y deja de avisar.
"""
import pathlib
import re
import sys

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:                                       # noqa: BLE001
    pass

CLASES = pathlib.Path(__file__).resolve().parent.parent / 'src' / 'content' / 'docs' / 'clases'

# Un diccionario con claves de texto: {"30111222": ...
COMPUESTA = re.compile(r'\{\s*["\'][^"\']+["\']\s*:')
# Una lista de cosas compuestas: [[ , [( , [{
LISTA_DE = re.compile(r'\[\s*[\[({]')


def revisar():
    faltan = []
    # Las clases de páginas web (el catálogo y lo que venga) y las de la Expo viven en su carpeta.
    for pagina in sorted([*CLASES.glob('*.mdx'), *(CLASES.parent / 'web').glob('*.mdx'),
                          *(CLASES.parent / 'preparando-expo').glob('*.mdx'),
                          *(CLASES.parent / 'mas-alla').glob('*.mdx')]):
        texto = pagina.read_text(encoding='utf-8')
        for inicio in re.finditer(r'<EjercicioPython\b', texto):
            corte = texto.index('\n>', inicio.end())
            fin = texto.index('</EjercicioPython>', corte)
            cabecera, enunciado = texto[inicio.end():corte], texto[corte + 2:fin]
            titulo = re.search(r'titulo="([^"]*)"', cabecera).group(1)

            if 'datos={`' in cabecera or 'sin-ejemplo' in enunciado:
                continue
            tests = re.search(r'tests=\{`(.*?)`\}', cabecera, re.S)
            if not tests:
                continue
            arma_estructura = COMPUESTA.search(tests.group(1)) or LISTA_DE.search(tests.group(1))
            # El literal tiene que estar escrito. Un bloque de código o una
            # flecha no alcanzan: pueden estar mostrando las llamadas.
            muestra_ejemplo = COMPUESTA.search(enunciado) or LISTA_DE.search(enunciado)
            if arma_estructura and not muestra_ejemplo:
                faltan.append((pagina.stem, titulo))
    return faltan


faltan = revisar()
if not faltan:
    print('✅ Todos los enunciados muestran con qué datos se trabaja.')
    sys.exit(0)

print(f'⚠️  {len(faltan)} ejercicio(s) piden trabajar con datos que no muestran:\n')
for clase, titulo in faltan:
    print(f'   {clase:24} {titulo}')
print('\nAgregales un bloque con la entrada y la salida, como en "Las marcas del mes".')
sys.exit(1)
