"""Arma el tutorial de la encuesta: graba, une los cuadros, renderiza y le pone la voz.

    python armar.py                 (graba de nuevo la encuesta publicada, renderiza y mezcla la voz)
    python armar.py --sin-grabar    (usa la grabación que ya está)
    python armar.py --sin-voz       (sin la voz: cada paso a su ritmo, como la primera versión)
    python armar.py --solo-voz      (vuelve a mezclar la voz sobre el render que ya está)

1. Con la voz (voz/00.m4a … 10.m4a, una por frase de guiones/tutorial-encuesta.md), mide cuánto dura
   cada frase y escribe minimos.json: cada paso de la grabación dura por lo menos su frase.
2. grabar.mjs completa la encuesta sola y guarda los cuadros y los pasos (grabacion/).
3. armar-clip.py une los cuadros en grabacion/pantalla.mp4.
4. Acá: copia el clip a hf/assets, pone en hf/index.html cuánto dura cada parte y cuándo empieza cada
   paso, y renderiza a hf/renders/tutorial-encuesta.mp4 (HyperFrames 0.9.69).
5. Mezcla la voz (../mezcla_voz.py) → hf/renders/tutorial-encuesta-voz.mp4.

La música (la misma pista del video de promoción, de Pixabay) y la voz no se suben.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
HF = AQUI / 'hf'
VOZ = AQUI / 'voz'
sys.path.insert(0, str(AQUI.parent))
from mezcla_voz import hablado, mezclar, region_hablada   # noqa: E402

# Qué frase va con qué paso de la grabación (00 es la entrada y 10 la salida: no son de la grabación)
FRASES = {'01': 'abrir', '02': 'dias', '03': 'horario', '04': 'flechas', '05': 'agregar', '06': 'otro',
          '07': 'avisar', '08': 'enviar', '09': 'gracias'}
RESPIRO = 0.2   # cuánto después de que arranca un paso empieza a hablar
# El toque principal de un paso cae con la palabra que nombra lo que se toca: (segundo del archivo de
# voz donde la dice, cuánto tarda el paso en llegar al toque sin esperar: el desplazamiento y el
# movimiento del dedo de grabar.mjs). Toma del 28/11: "la barra", "agregar", "enviar".
ANTES = {'horario': ('03', 3.10, 2.25), 'agregar': ('05', 2.00, 0.60), 'enviar': ('08', 1.30, 1.35)}
# Frases que salieron más fuertes o más suaves que el resto, en dB (la del 27/11 bajaba 3 dB "Con las
# flechas", que había salido agresiva; la del 28/11 no lo necesita)
AJUSTE = {}
# La "s" de "Ahora te toca a vos" (28/11) es cortita y suave, y los platillos de la música la tapaban:
# agudos de más solo en ese tramo del archivo (desde, hasta, dB)
REALCE = {'10': (1.33, 1.53, 9)}
# Hasta qué segundo del archivo se usa (si no, hasta que termina de hablar). La 10 decía "¡Te esperamos
# del 1 al 4 de diciembre!", y desde el 30/11 la inscripción es solo el viernes 4: termina en "minuto".
HASTA = {'10': 3.85}

solo_voz = '--solo-voz' in sys.argv
con_voz = VOZ.exists() and '--sin-voz' not in sys.argv


def npx(*args):
    subprocess.run(['npx', '-y', 'hyperframes@0.9.69', *args], cwd=HF, check=True, shell=(sys.platform == 'win32'))


def poner(html, patron, valor):
    html, n = re.subn(patron, valor, html)
    assert n == 1, f'no encontré {patron}'
    return html


dura = {f.stem: hablado(f) for f in sorted(VOZ.glob('*.m4a'))} if con_voz else {}
for num, hasta in HASTA.items():   # las que se cortan antes duran lo que queda
    if num in dura:
        dura[num] = hasta - max(0, region_hablada(VOZ / f'{num}.m4a')[0] - 0.08)
INICIO = max(3.0, 0.3 + dura.get('00', 0) + 0.4)    # cuándo aparece la encuesta (después de la entrada)
SALIDA = max(4.8, 0.3 + dura.get('10', 0) + 1.5)    # cuánto dura la salida con el QR

if not solo_voz:
    minimos = {}
    for num, paso in FRASES.items():
        if num in dura:
            minimos[paso] = {'min': round(max(RESPIRO + dura[num] + 0.45, 2.6 if paso == 'gracias' else 0), 2)}
            if paso in ANTES:
                # la voz arranca en el paso + RESPIRO, desde 0,08 s antes de donde se empieza a hablar
                archivo, palabra, llegar = ANTES[paso]
                ini = region_hablada(VOZ / f'{archivo}.m4a')[0]
                minimos[paso]['antes'] = round(max(0, RESPIRO + palabra - (ini - 0.08) - llegar), 2)
    (AQUI / 'minimos.json').write_text(json.dumps(minimos, indent=2))
    if '--sin-grabar' not in sys.argv:
        subprocess.run(['node', 'grabar.mjs'], cwd=AQUI, check=True)
        subprocess.run([sys.executable, 'armar-clip.py'], cwd=AQUI, check=True)

clip = AQUI / 'grabacion' / 'pantalla.mp4'
video = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(clip)],
                             capture_output=True, text=True, check=True).stdout)
pasos = {p['id']: p['t'] for p in json.loads((AQUI / 'grabacion' / 'pasos.json').read_text())}
fin = INICIO + video - 0.1
total = fin + SALIDA
render = HF / 'renders' / 'tutorial-encuesta.mp4'

if not solo_voz:
    shutil.copy(clip, HF / 'assets' / 'pantalla.mp4')
    html = (HF / 'index.html').read_text(encoding='utf-8')
    html = poner(html, r'const INICIO = [\d.]+;', f'const INICIO = {INICIO:.3f};')
    html = poner(html, r'const VIDEO = [\d.]+;', f'const VIDEO = {video:.3f};')
    html = poner(html, r'const PASOS = \{[^}]*\};', f'const PASOS = {json.dumps(pasos)};')
    html = poner(html, r'(id="root"[^>]*data-duration=")[\d.]+', rf'\g<1>{total:.3f}')
    html = poner(html, r'(id="e1"[^>]*data-duration=")[\d.]+', rf'\g<1>{INICIO + 0.2:.3f}')
    html = poner(html, r'(id="v-pantalla"[^>]*data-start=")[\d.]+(" data-duration=")[\d.]+', rf'\g<1>{INICIO:.3f}\g<2>{video:.3f}')
    html = poner(html, r'(id="e3"[^>]*data-start=")[\d.]+(" data-duration=")[\d.]+', rf'\g<1>{fin:.3f}\g<2>{SALIDA:.3f}')
    html = poner(html, r'(id="musica"[^>]*data-duration=")[\d.]+', rf'\g<1>{total:.3f}')
    (HF / 'index.html').write_text(html, encoding='utf-8')

    npx('lint')
    (HF / 'renders').mkdir(exist_ok=True)
    npx('render', '-o', str(render), '--quality', 'looks')
    print(f'\ntutorial: {total:.1f} s')

if con_voz:
    clips = [(VOZ / '00.m4a', 0.3)] if '00' in dura else []
    clips += [(VOZ / f'{num}.m4a', INICIO + pasos[paso] + RESPIRO, AJUSTE.get(num, 0))
              for num, paso in FRASES.items() if num in dura]
    if '10' in dura:
        clips.append((VOZ / '10.m4a', fin + 0.3))
    for i, clip in enumerate(clips):
        num = clip[0].stem
        if num in REALCE or num in HASTA:
            ini, hasta = region_hablada(clip[0])
            clips[i] = {'archivo': clip[0], 'en': clip[1], 'db': (clip[2:] or (0,))[0],
                        'desde': max(0, ini - 0.08), 'hasta': HASTA.get(num, hasta + 0.12)}
            if num in REALCE:
                clips[i]['realce'] = REALCE[num]
    # la toma del 28/11 (ver mezcla_voz.py); con --perfil=otro sale aparte, para comparar
    perfil = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--perfil=')), None)
    nombre = f'tutorial-encuesta-voz-{perfil}.mp4' if perfil else 'tutorial-encuesta-voz.mp4'
    mezclar(render, clips, HF / 'renders' / nombre, HF / 'renders' / f'_voz-{perfil or "ropero"}',
            perfil=perfil or 'ropero')
