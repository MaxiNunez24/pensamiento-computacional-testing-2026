"""Arma el video de promoción con una pista de música, con todos los cortes en sus golpes.

    python armar-version.py glitch-hop              (o standard-02, melodic-dubstep, o todas)
    python armar-version.py glitch-hop --base       (además deja hf/ armado con esa pista)
    python armar-version.py glitch-hop --sin-grabar (usa las escenas del motor ya grabadas)
    python armar-version.py glitch-hop --solo=web   (graba solo esas escenas, separadas por coma)

Para cada pista:
1. Graba las escenas del motor (motor/*.html) al tempo de la pista (?golpe=...).
2. Copia la composición a versiones/<pista>/, con el golpe G, los tiempos y la música puestos:
   cada elemento con data-b0/data-b1 (golpe de entrada y de salida) recibe su data-start y su
   data-duration.
3. La renderiza a hf/renders/<pista>.mp4.

Los números de cada pista salen de `npx hyperframes beats <pista>.mp3 --json` (los golpes) y de
buscar el drop: el golpe donde la energía salta. El drop cae en el corte 1 (golpe 8 del video).
Necesita FFmpeg en el PATH, Node y el repo del motor en D:/Dev/motor-animaciones (no se toca).
"""
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
HF = AQUI / 'hf'
MOTOR = Path('D:/Dev/motor-animaciones')
PUERTO = 8123
ESCENAS_MOTOR = ['desde-cero', 'ia-por-dentro', 'web']
# Las escenas con caídas rápidas necesitan más desenfoque de movimiento (si no, quedan "fantasmas")
DESENFOQUE = {'desde-cero': 10, 'ia-por-dentro': 6, 'web': 8}

PISTAS = {
    # golpe: segundos por golpe en ese tramo · drop: segundo de la pista donde entra con todo.
    # En los glitch hop va el ÚLTIMO drop, el más lleno (pedido de Maxi del 19/11). Los primeros
    # eran 59.105 s (The_Mountain) y 67.665 s (vjgalaxy).
    # tramos: los pedazos de la pista que forman la música del video, en segundos y siempre en frases
    # enteras (cada 32 golpes). El video dura 172 golpes (desde el 29/11, con las pausas entre frases)
    # y la pista se termina antes: el tercer tramo repite una frase del medio en vez de caer en el
    # final (casi en silencio), y así termina en un compás que empalma con el principio (loop de
    # Instagram). Los compases que se agregaron para las pausas son un compás de la pista que se
    # repite (el segundo tramo arranca un compás antes de donde terminó el primero, y el cuarto
    # igual): así cada corte sigue cayendo en el mismo lugar de la frase de la música.
    'glitch-hop': {'archivo': 'glitch-hop-the-mountain.mp3', 'golpe': 0.4615, 'drop': 103.415,
                   'tramos': [(99.725, 108.955), (107.109, 147.725), (118.195, 125.579), (123.733, 145.885)],
                   'credito': 'Glitch Hop, de The_Mountain (Pixabay)'},
    # En esta pista el detector de golpes se pierde después del drop (el tema tiene un tempo fijo), así
    # que los tramos salen de la grilla desde el drop: [drop - 8G, drop + 88G] y [drop + 24G, drop + 76G].
    # El segundo arranca en el mismo lugar de la frase donde cortó el primero (6 compases adentro).
    'standard-02': {'archivo': 'standard-glitch-hop-02.mp3', 'golpe': 0.4245, 'drop': 142.035,
                    'tramos': [(138.639, 179.391), (152.223, 174.297)],
                    'credito': 'Standard Glitch Hop 02, de vjgalaxy (Pixabay)'},
    'melodic-dubstep': {'archivo': 'melodic-dubstep-berrydeep.mp3', 'golpe': 0.415, 'drop': 92.735,
                        'credito': 'Melodic Dubstep, de BerryDeep (Pixabay)'},
}


# La voz de Maxi (voz/, no se sube), en trozos: (archivo, desde, hasta (segundos del archivo), golpe
# del video donde entra, respiro en segundos, opciones). Los cortes salen de los silencios de cada
# archivo (silencedetect) y de dónde dice cada palabra (faster-whisper), y la animación está corrida
# para que lo que se ve caiga con lo que se dice (toma del 28/11; cada palabra cae donde caía en la
# del 27/11, salvo donde se movió la animación):
#   00 "en" y "programar" → EN_MARZO y PROGRAMAR en hf/index.html
#   01 "desde la base" → las cajas de motor/desde-cero.html
#   04 se parte en tres, una por pantalla: pedirle (golpe 44), crear (48), darte cuenta (54)
#   03 la escena del motor sigue a la voz: tokens con "pedacitos", atención con "se fija"
#   06 arranca antes y "las publicás" cae con el "✓ Publicada" del motor (35,85 s)
#   08 "(y) las clases son así" → el giro se acelera (el título entra en el golpe 109.6, con "así")
#   10 "el viernes 4" → late la fecha y entra el cartel del instructor (golpe 138.6). Desde el 30/11 la
#      inscripción es solo el viernes 4: queda solo "El viernes 4 estoy yo para inscribirte y responder
#      tus dudas" (el "Inscripciones" suelto no cuadraba de tono; la palabra queda escrita arriba)
#   11 sin la encuesta (30/11): solo "Te esperamos el viernes 4…" → el cartel magenta (golpe 158)
# Entre frase y frase queda medio segundo o más (pedido de Maxi del 29/11: una frase arrancaba
# antes de que terminara la otra). Para eso el video tiene dos compases más que la toma anterior:
# dos golpes después de "desde la base" (golpe 16) y dos antes de la IA por dentro (20), y en el
# cierre dos antes del curso (116) y dos antes de la inscripción (128).
# apretar: los silencios de adentro que pasan de 0,3 s quedan en 0,2 s.
VOZ = [
    ('00-Gancho.m4a', 0.55, 3.72, 0, 0.0, {}),
    ('01-Desde cero.m4a', 0.52, 4.55, 8, -0.1, {'apretar': True}),
    ('02-Parte 1.m4a', 0.42, 1.08, 18, 0.08, {}),
    ('02-Parte 1.m4a', 1.40, 2.80, 18, 1.09, {}),   # ya sin apurar: con la pausa de la coma
    ('03-IA por dentro.m4a', 0.19, 8.45, 24, 0.47, {}),
    ('04-Usos.m4a', 0.24, 1.85, 44, 0.1, {}),
    ('04-Usos.m4a', 2.10, 4.35, 48, 0.4, {}),
    ('04-Usos.m4a', 4.70, 7.30, 54, 0.2, {}),
    ('05-Parte 2.m4a', 0.47, 1.20, 64, 0.05, {}),
    ('05-Parte 2.m4a', 1.24, 1.98, 64, 0.86, {}),
    ('06-Web.m4a', 0.26, 3.98, 68, 1.9, {}),
    ('06-Web.m4a', 4.50, 6.25, 68, 6.21, {}),
    ('07-Trabajos.m4a', 0.20, 5.85, 92, 0.2, {}),
    ('08-El giro.m4a', 0.22, 6.35, 108, -0.70, {'apretar': True}),
    ('09-El curso.m4a', 0.35, 6.70, 122, -0.2, {'apretar': True, 'tempo': 1.04}),
    ('10-Inscripción.m4a', 3.70, 7.25, 138, -0.1, {'apretar': True}),
    # 30/11: sin la encuesta (se retoma después de la inscripción): de la 11 queda solo "Te esperamos el
    # viernes 4 en las inscripciones", sobre la pantalla de los días y el horario
    ('11-Encuesta.m4a', 5.26, 8.20, 158, 0.0, {'realce': (2.42, 10)}),   # la "s" de "inscripciones"
]


def poner_voz(nombre):
    """Mezcla la voz sobre el render (ver ../mezcla_voz.py: la voz limpia, la música más baja y todo a
    -10 LUFS). Sale <pista>-voz.mp4."""
    sys.path.insert(0, str(AQUI.parent))
    from mezcla_voz import mezclar
    G = PISTAS[nombre]['golpe']
    clips = [dict(archivo=AQUI / 'voz' / archivo, desde=desde, hasta=hasta, en=golpe * G + respiro, **op)
             for archivo, desde, hasta, golpe, respiro, op in VOZ]
    # El glitch hop es denso: con −3 dB la voz quedaba apenas por encima (27/11). Más abajo, y que se
    # corra un poco más cuando se habla
    mezclar(HF / 'renders' / f'{nombre}.mp4', clips, HF / 'renders' / f'{nombre}-voz.mp4', HF / 'renders' / '_voz',
            musica_db=-7.0, ducking=4, perfil='ropero-seco')   # la toma del 28/11, sin sala (29/11, ver mezcla_voz.py)
    if nombre == 'glitch-hop':
        # la que se comparte, con un nombre que se entienda si alguien la descarga (2/12)
        shutil.copyfile(HF / 'renders' / f'{nombre}-voz.mp4', HF / 'renders' / 'curso-ia-web-2027.mp4')


def npx(*args, cwd):
    subprocess.run(['npx', '-y', 'hyperframes@0.9.69', *args], cwd=cwd, check=True, shell=(sys.platform == 'win32'))


def grabar_motor(nombre, golpe, solo=None):
    servidor = subprocess.Popen([sys.executable, '-m', 'http.server', str(PUERTO), '--bind', '127.0.0.1'],
                                cwd=AQUI / 'motor', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(1.5)
        for escena in (solo or ESCENAS_MOTOR):
            salida = HF / 'assets' / f'{escena}-{nombre}.mp4'
            subprocess.run(['node', 'herramientas/video.js', '--base', f'http://127.0.0.1:{PUERTO}',
                            '--url', f'{escena}.html?golpe={golpe}', '--ancho', '1080', '--alto', '1920',
                            '--desenfoque', str(DESENFOQUE[escena]), '--obturador', '0.35', '--subtitulos', 'no',
                            '--salida', str(salida)], cwd=MOTOR, check=True)
    finally:
        servidor.terminate()


def golpes_del_video(html):
    return float(re.search(r'id="root"[^>]*data-b1="([\d.]+)"', html).group(1))


def armar_musica(p, golpes, salida):
    """La música del video: los tramos de la pista, uno atrás de otro (sin tramos, de corrido desde
    8 golpes antes del drop)."""
    G = p['golpe']
    tramos = p.get('tramos') or [(p['drop'] - 8 * G, p['drop'] - 8 * G + golpes * G)]
    partes = ''.join(f'[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,'
                     f'afade=t=out:st={b - a - 0.012:.3f}:d=0.012[t{i}];' for i, (a, b) in enumerate(tramos))
    filtro = partes + ''.join(f'[t{i}]' for i in range(len(tramos))) + f'concat=n={len(tramos)}:v=0:a=1[m]'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(HF / 'assets' / 'musica' / p['archivo']),
                    '-filter_complex', filtro, '-map', '[m]', '-c:a', 'libmp3lame', '-q:a', '2', str(salida)], check=True)


def poner_tiempos(html, p):
    """Recalcula data-start/data-duration desde data-b0/data-b1, y pone G y la música."""
    G = p['golpe']

    def etiqueta(m):
        tag = m.group(0)
        b0 = re.search(r'data-b0="([\d.]+)"', tag)
        if not b0:
            return tag
        num = lambda attr, defecto: float(re.search(rf'{attr}="(-?[\d.]+)"', tag).group(1)) if f'{attr}="' in tag else defecto
        inicio = num('data-b0', 0) * G + num('data-d0', 0)
        fin = num('data-b1', 0) * G + num('data-d1', 0)
        tag = re.sub(r'data-start="[\d.]+"', f'data-start="{inicio:.3f}"', tag)
        return re.sub(r'data-duration="[\d.]+"', f'data-duration="{fin - inicio:.3f}"', tag)

    html = re.sub(r'<[a-z]+ [^>]*data-b0="[^>]*>', etiqueta, html)
    html, n = re.subn(r'const G = [\d.]+;', f'const G = {G};', html)
    assert n == 1, 'no encontré "const G"'
    html, n = re.subn(r'(<audio id="musica" src="assets/)[^"]+(")', r'\g<1>musica.mp3\g<2>', html)
    assert n == 1, 'no encontré el <audio id="musica">'
    html = re.sub(r'data-media-start="[\d.]+"', 'data-media-start="0"', html)
    return html


def armar(nombre, base=False, grabar=True, solo=None):
    p = PISTAS[nombre]
    if grabar:
        grabar_motor(nombre, p['golpe'], solo)

    carpeta = AQUI / 'versiones' / nombre
    if carpeta.exists():
        shutil.rmtree(carpeta)
    (carpeta / 'assets').mkdir(parents=True)
    for archivo in ['hyperframes.json', 'meta.json', 'package.json']:
        shutil.copy(HF / archivo, carpeta / archivo)
    for imagen in list((HF / 'assets').glob('*.png')) + list((HF / 'assets').glob('*.svg')):
        shutil.copy(imagen, carpeta / 'assets' / imagen.name)
    propios = {f'{e}-{nombre}.mp4': f'{e}.mp4' for e in ESCENAS_MOTOR}
    for origen, destino in propios.items():
        shutil.copy(HF / 'assets' / origen, carpeta / 'assets' / destino)
        if base:
            shutil.copy(HF / 'assets' / origen, HF / 'assets' / destino)
    original = (HF / 'index.html').read_text(encoding='utf-8')
    golpes = golpes_del_video(original)
    armar_musica(p, golpes, carpeta / 'assets' / 'musica.mp3')
    if base:
        shutil.copy(carpeta / 'assets' / 'musica.mp3', HF / 'assets' / 'musica.mp3')

    html = poner_tiempos(original, p)
    (carpeta / 'index.html').write_text(html, encoding='utf-8')
    if base:
        (HF / 'index.html').write_text(html, encoding='utf-8')

    npx('lint', cwd=carpeta)
    (HF / 'renders').mkdir(exist_ok=True)
    npx('render', '-o', str(HF / 'renders' / f'{nombre}.mp4'), '--quality', 'looks', cwd=carpeta)
    G = p['golpe']
    print(f'\n{nombre}: {60 / G:.1f} BPM, {golpes:.0f} golpes, {golpes * G:.2f} s')
    if (AQUI / 'voz').exists():
        poner_voz(nombre)


if __name__ == '__main__':
    opciones = [a for a in sys.argv[1:] if a.startswith('--')]
    pedidas = [a for a in sys.argv[1:] if not a.startswith('--')] or ['todas']
    for nombre in (PISTAS if pedidas == ['todas'] else pedidas):
        if '--solo-voz' in opciones:   # vuelve a mezclar la voz sobre el render que ya está
            poner_voz(nombre)
            continue
        solo = next((o.split('=', 1)[1].split(',') for o in opciones if o.startswith('--solo=')), None)
        armar(nombre, base='--base' in opciones, grabar='--sin-grabar' not in opciones, solo=solo)
