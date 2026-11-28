"""Arma el video "Poner tu página al día" (para las alumnas con el catálogo en su GitHub).

    python armar.py              (graba la escena con el motor y renderiza)
    python armar.py --sin-grabar (usa la escena ya grabada)
    python armar.py --sin-grabar --solo-preparar (pone los tiempos sin renderizar)

1. Copia la animación de la clase (src/animaciones/catalogo-actualizar.js) y el motor del curso a
   motor/, y la graba en vertical con el video.js del motor (sin tocar ese repo: solo se usa), con los
   subtítulos dentro de la imagen, para mirarlo sin sonido.
2. Pone en hf/index.html cuánto dura la escena y renderiza con HyperFrames 0.9.69:
   hf/renders/actualizar-catalogo.mp4.
"""
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
HF = AQUI / 'hf'
MOTOR = Path('D:/Dev/motor-animaciones')
PUERTO = 8124
INICIO = 4.0    # lo que dura la entrada
CIERRE = 4.0    # lo que dura el cierre


def poner(html, patron, valor):
    html, n = re.subn(patron, valor, html)
    assert n == 1, f'no encontré {patron}'
    return html


escena = HF / 'assets' / 'escena.mp4'
if '--sin-grabar' not in sys.argv:
    shutil.copy(RAIZ / 'src' / 'animaciones' / 'catalogo-actualizar.js', AQUI / 'motor')
    shutil.copy(RAIZ / 'node_modules' / 'motor-animaciones' / 'dist' / 'motor.min.js', AQUI / 'motor')
    servidor = subprocess.Popen([sys.executable, '-m', 'http.server', str(PUERTO), '--bind', '127.0.0.1'],
                                cwd=AQUI / 'motor', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(1.5)
        subprocess.run(['node', 'herramientas/video.js', '--base', f'http://127.0.0.1:{PUERTO}', '--url', 'escena.html',
                        '--ancho', '1080', '--alto', '1920', '--subtitulos', 'quemados', '--desenfoque', '3',
                        '--salida', str(escena)], cwd=MOTOR, check=True)
    finally:
        servidor.terminate()

dura = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(escena)],
                            capture_output=True, text=True, check=True).stdout)
fin = INICIO + dura
total = fin + CIERRE
html = (HF / 'index.html').read_text(encoding='utf-8')
html = poner(html, r'const ESCENA = [\d.]+;', f'const ESCENA = {dura:.3f};')
html = poner(html, r'(id="root"[^>]*data-duration=")[\d.]+', rf'\g<1>{total:.3f}')
html = poner(html, r'(id="v-escena"[^>]*data-start=")[\d.]+(" data-duration=")[\d.]+', rf'\g<1>{INICIO}\g<2>{dura:.3f}')
html = poner(html, r'(id="e3"[^>]*data-start=")[\d.]+(" data-duration=")[\d.]+', rf'\g<1>{fin:.3f}\g<2>{CIERRE}')
html = poner(html, r'(id="musica"[^>]*data-duration=")[\d.]+', rf'\g<1>{total:.3f}')
html = poner(html, r'(id="tapa"[^>]*data-start=")[\d.]+(" data-duration=")[\d.]+', rf'\g<1>{INICIO}\g<2>{dura:.3f}')

# Los subtítulos, grandes: los del .srt que exporta el motor, corridos lo que dura la entrada
def segundos(marca):
    h, m, s = marca.replace(',', '.').split(':')
    return int(h) * 3600 + int(m) * 60 + float(s)

subs = []
for bloque in re.split(r'\n\s*\n', (HF / 'assets' / 'escena.srt').read_text(encoding='utf-8').strip()):
    lineas = bloque.strip().splitlines()
    desde, hasta = [segundos(x.strip()) for x in lineas[1].split('-->')]
    texto = ' '.join(lineas[2:]).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    subs.append(f'        <div class="sub clip" data-start="{INICIO + desde:.3f}" data-duration="{hasta - desde:.3f}">{texto}</div>')
html = re.sub(r'(<!-- SUBTITULOS: los pone armar.py -->\n).*?(        <!-- /SUBTITULOS -->)',
              lambda m: m.group(1) + ''.join(x + '\n' for x in subs) + m.group(2), html, flags=re.S)
(HF / 'index.html').write_text(html, encoding='utf-8')

if '--solo-preparar' in sys.argv:   # para mirar con snapshot antes de renderizar
    sys.exit()

npx = lambda *a: subprocess.run(['npx', '-y', 'hyperframes@0.9.69', *a], cwd=HF, check=True, shell=(sys.platform == 'win32'))
npx('lint')
(HF / 'renders').mkdir(exist_ok=True)
npx('render', '-o', str(HF / 'renders' / 'actualizar-catalogo.mp4'), '--quality', 'looks')
print(f'\nactualizar-catalogo: {total:.1f} s')
