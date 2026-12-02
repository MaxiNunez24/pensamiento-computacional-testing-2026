"""La mezcla de la voz de Maxi sobre un video ya renderizado (la usan promo-2027 y tutorial-encuesta).

    from mezcla_voz import mezclar
    mezclar(render, [(Path('voz/00.m4a'), 0.25), (Path('voz/04.m4a'), 12.0, -3), ...], salida, temporal)

Cada clip es (archivo, segundo del video donde empieza a hablar) y, si hace falta, unos dB de más o de
menos para esa frase sola (ej. una que salió "agresiva"). Antes, cada frase se lleva a la misma
sonoridad, así ninguna sobresale. Para acomodar la voz a la animación, un clip también puede ser un
dict con un trozo del archivo: {archivo, en, desde, hasta, apretar (achica los silencios de adentro),
tempo (atempo, sin pasar de 1,06 para que no se note), realce (desde, [hasta,] dB de agudos), db}.

La voz (27/11, después de probar dos extremos):
- 26/11 con reductor de ruido fuerte: "en una caja", sin graves;
- 26/11 con sala estéreo y realce de agudos: les sonó "a publicidad de tecnología";
- 27/11 sin nada de eso: a Maxi le sonó rara, seca.
Queda en el medio: sin reductor de ruido (las grabaciones vienen limpias), cuerpo en los graves, menos
"caja", un poco de presencia, un de-esser suave, compresión suave y una sala corta en estéreo, baja.
No lleva autotune: en la voz hablada no afina nada, solo la vuelve robótica.

La música baja `musica_db` y, mientras se habla, el sidechain la baja `ducking` veces más (ratio).
Los niveles van con ganancias fijas medidas en dos pasadas, no con loudnorm dinámico, que subía y
bajaba la música entre frase y frase. Todo termina a −10 LUFS (a −14, lo que pide Instagram, en el
celular se escuchaba bajo; 30/11): el limitador baja como mucho 3 dB y casi nunca, así que no satura.
"""
import re
import subprocess
from pathlib import Path

import numpy as np

CADENA_VOZ = ','.join([
    'highpass=f=75',
    'equalizer=f=150:t=q:w=1.0:g=2',          # cuerpo
    'equalizer=f=400:t=q:w=1.2:g=-2',         # menos "caja"
    'equalizer=f=3500:t=q:w=1.2:g=1',         # presencia, apenas
    'highshelf=f=9000:g=-1',
    'deesser=i=0.2:m=0.5:f=0.5',              # las eses (suave: si no, se comía la "s" final)
    'acompressor=threshold=-22dB:ratio=2:attack=15:release=150:knee=6',
])
# La sala: dos ecos cortos distintos a cada lado (así suena estéreo) y bien por debajo de la voz
SALA_IZQ = 'aecho=0.8:0.8:19|37|61|89:0.3|0.22|0.15|0.08'
SALA_DER = 'aecho=0.8:0.8:23|43|71|101:0.3|0.22|0.15|0.08'
SALA_NIVEL = 0.11
FRASE_LUFS = -21.0   # cada frase se lleva a esto antes de mezclarlas

# La toma del 28/11 se grabó con el celular adentro del ropero: la ropa se come los agudos y deja la
# voz seca y "encajonada". Para esa: más corte en la caja, un poco más de presencia y aire, y además de
# la sala corta, una cola (ecos más largos, distintos a cada lado) que le da el aire de una habitación
PERFILES = {
    'normal': {'cadena': CADENA_VOZ, 'izq': [SALA_IZQ], 'der': [SALA_DER], 'nivel': SALA_NIVEL},
    'ropero': {
        # Maxi la siente más grave de lo que suena (28/11): graves de más, la caja recortada justo
        # (si se recorta mucho, adelgaza) y la presencia apenas, que si no la vuelve más aguda
        'cadena': ','.join([
            'highpass=f=60',
            'lowshelf=f=160:g=3.5',                 # cuerpo, la voz grave
            'equalizer=f=380:t=q:w=1.2:g=-2.5',     # la caja del ropero
            'equalizer=f=3000:t=q:w=1.2:g=0.5',
            'highshelf=f=8000:g=-1.5',
            'deesser=i=0.2:m=0.5:f=0.5',
            'acompressor=threshold=-22dB:ratio=2:attack=15:release=150:knee=6',
            # los golpes de las consonantes ("p", "c", "d"): pasaban 4-5 dB por encima del resto de la voz
            # y a −10 LUFS los aplastaba el limitador final, que en la compu se oía como voz saturada
            # (30/11). Este los baja antes, suave y mirando los picos
            'aresample=192000',
            'acompressor=threshold=-15dB:ratio=4:attack=0.5:release=60:knee=4:detection=peak',
            # y un tope apenas arriba para el golpe que arranca de golpe después de un silencio (la "c"
            # de "cero"), que el compresor no llega a agarrar
            'alimiter=limit=0.2:attack=1:release=40:level=false:latency=1',
            'aresample=48000',
        ]),
        'izq': [SALA_IZQ, 'aecho=0.8:0.7:113|167|239|331|433:0.26|0.19|0.13|0.08|0.04'],
        'der': [SALA_DER, 'aecho=0.8:0.7:127|181|257|353|461:0.26|0.19|0.13|0.08|0.04'],
        'nivel': 0.15,
    },
}
# Con los ecos repetidos la sala sonaba "metálica" en la compu (29/11: los ecos fijos se suman con la
# voz y refuerzan unas frecuencias y anulan otras). Esta es una reverb de verdad: la voz pasa por la
# respuesta de una habitación (ver respuesta_sala), distinta a cada lado, así suena estéreo
PERFILES['ropero-sala'] = {**PERFILES['ropero'], 'sala': {'rt60': 0.55, 'predelay': 0.014}, 'nivel': 0.22}
# La misma voz sin ninguna sala, para comparar (a Maxi la reverb de habitación le pareció "un montón")
PERFILES['ropero-seco'] = {**PERFILES['ropero'], 'nivel': 0}


def respuesta_sala(salida, rt60=0.55, predelay=0.014, seg=1.2, tasa=48000, semilla=401):
    """La respuesta de una habitación (lo que "devuelve" la sala a un chasquido), en estéreo: unas
    primeras reflexiones sueltas y después una cola de ruido que se apaga en rt60 segundos (los agudos
    antes que los graves, como en una habitación con muebles). Sale igual siempre (semilla fija)."""
    rng = np.random.default_rng(semilla)
    n = int(seg * tasa)
    t = np.arange(n) / tasa
    lados = []
    for _ in range(2):
        r = np.zeros(n)
        # primeras reflexiones: paredes, techo y piso, en los primeros 70 ms
        for _ in range(14):
            k = int((predelay + rng.uniform(0.004, 0.07)) * tasa)
            r[k] += rng.uniform(0.25, 0.6) * rng.choice([-1, 1])
        # la cola: ruido que crece en 20 ms y se apaga; los agudos se apagan en la mitad del tiempo
        ruido = rng.standard_normal(n)
        graves = np.convolve(ruido, np.ones(6) / 6, mode='same')
        agudos = ruido - graves
        sube = np.clip((t - predelay) / 0.02, 0, 1)
        cola = sube * (graves * 10 ** (-3 * t / rt60) + 0.6 * agudos * 10 ** (-3 * t / (rt60 / 2)))
        r += 0.35 * cola
        lados.append(r)
    ir = np.stack(lados, axis=1)
    ir /= np.sqrt((ir ** 2).sum(axis=0)).max()
    pcm = (np.clip(ir, -1, 1) * 32767).astype('<i2')
    import wave
    with wave.open(str(salida), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(tasa); w.writeframes(pcm.tobytes())


def medir_lufs(archivo):
    """La sonoridad integrada (LUFS) de un audio, con el ebur128 de ffmpeg."""
    salida = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(archivo), '-af', 'ebur128', '-f', 'null', '-'],
                            capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', salida)[-1])


def duracion(archivo):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0',
                                 str(archivo)], capture_output=True, text=True, check=True).stdout)


def region_hablada(archivo):
    """Desde y hasta dónde se habla en un archivo (segundos). Los sonidos sueltos de menos de 0,25 s
    en las puntas (el clic de cortar la grabación, una respiración) no cuentan."""
    total = duracion(archivo)
    salida = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(archivo), '-af', 'silencedetect=n=-38dB:d=0.2',
                             '-f', 'null', '-'], capture_output=True, text=True).stderr
    inicios = [float(x) for x in re.findall(r'silence_start: (-?[\d.]+)', salida)]
    fines = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', salida)]
    # los tramos con sonido son los huecos entre silencios
    cortes = sorted([(max(0, i), 'i') for i in inicios] + [(f, 'f') for f in fines])
    sonido, desde = [], 0.0
    for t, tipo in cortes:
        if tipo == 'i':
            if t - desde > 0.01:
                sonido.append((desde, t))
        else:
            desde = t
    if not inicios or (fines and max(fines) > max(inicios)):
        sonido.append((desde, total))
    while len(sonido) > 1 and sonido[0][1] - sonido[0][0] < 0.25:
        sonido.pop(0)
    while len(sonido) > 1 and sonido[-1][1] - sonido[-1][0] < 0.25:
        sonido.pop()
    return (sonido[0][0], sonido[-1][1]) if sonido else (0.0, total)


def hablado(archivo):
    """Cuánto dura lo que se dice en un archivo, sin los silencios ni los ruidos de las puntas."""
    desde, hasta = region_hablada(archivo)
    return hasta - desde


def mezclar(render, clips, salida, temporal, musica_db=-3.0, ducking=3, voz_lufs=-16.0, perfil='normal', total_lufs=-10.0):
    P = PERFILES[perfil]
    temporal.mkdir(parents=True, exist_ok=True)
    dura = duracion(render)

    # 1 · La voz sola: cada frase a la misma sonoridad, en su lugar, y procesada
    entradas, filtros, sonoridad = [], [], {}
    for i, clip in enumerate(clips):
        if isinstance(clip, dict):
            c = clip
        else:
            archivo, segundo, extra = (*clip, 0)[:3]
            ini, fin = region_hablada(archivo)
            c = {'archivo': archivo, 'en': segundo, 'db': extra, 'desde': max(0, ini - 0.08), 'hasta': fin + 0.12}
        archivo = Path(c['archivo'])
        if archivo not in sonoridad:
            sonoridad[archivo] = medir_lufs(archivo)
        ganancia = FRASE_LUFS - sonoridad[archivo] + c.get('db', 0)
        entradas += ['-i', str(archivo)]
        pasos = ['aformat=sample_rates=48000:channel_layouts=mono']
        if 'desde' in c:
            # un trozo del archivo, con fundidos cortitos para que el corte no haga "clic"
            largo = c['hasta'] - c['desde']
            pasos += [f"atrim=start={c['desde']}:end={c['hasta']}", 'asetpts=PTS-STARTPTS',
                      'afade=t=in:d=0.03', f'afade=t=out:st={largo - 0.05:.3f}:d=0.05']
        else:
            pasos.append('silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.08')
        if c.get('apretar'):
            pasos.append('silenceremove=stop_periods=-1:stop_duration=0.3:stop_threshold=-38dB:stop_silence=0.2')
        if c.get('realce'):
            # agudos de más desde un segundo del trozo (y hasta otro, si se da): para una "s" que salió
            # muy suave y la tapan los platillos de la música
            *tramo, db = c['realce']
            cuando = f'gte(t,{tramo[0]})' if len(tramo) == 1 else f'between(t,{tramo[0]},{tramo[1]})'
            pasos.append(f"highshelf=f=3500:g={db}:enable='{cuando}'")
        if c.get('tempo'):
            pasos.append(f"atempo={c['tempo']}")
        pasos += [f'volume={ganancia:.2f}dB', f"adelay={round(c['en'] * 1000)}:all=1"]
        filtros.append(f'[{i}:a]' + ','.join(pasos) + f'[v{i}]')
    n = len(clips)
    filtros.append(''.join(f'[v{i}]' for i in range(n)) +
                   f'amix=inputs={n}:normalize=0:duration=longest,apad=whole_dur={dura:.3f},{P["cadena"]}[a]')
    seca = temporal / 'voz.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *entradas, '-filter_complex', ';'.join(filtros),
                    '-map', '[a]', '-c:a', 'pcm_s24le', str(seca)], check=True)
    voz_db = voz_lufs - medir_lufs(seca)

    # 2 · La mezcla: la voz al centro con la sala a los costados, y la música que se corre al hablar
    if 'sala' in P:
        # la reverb va en una pasada aparte: adentro del mismo filtro, afir cortaba la mezcla a los 12 s
        respuesta, mojada = temporal / 'sala.wav', temporal / 'sala-mojada.wav'
        respuesta_sala(respuesta, **P['sala'])
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(seca), '-i', str(respuesta), '-filter_complex',
                        '[0:a]aformat=sample_rates=48000:channel_layouts=stereo[v];[v][1:a]afir=dry=1:wet=1:irnorm=-1[a]',
                        '-map', '[a]', '-c:a', 'pcm_s24le', str(mojada)], check=True)
        sala = (f'[2:a]volume={voz_db:.2f}dB,highpass=f=200,lowpass=f=8000,volume={P["nivel"]}[sala];'
                '')
        extra, partir = ['-i', str(mojada)], 'asplit=2[vc][k]'
    else:
        sala = (f'[vl]{",".join(P["izq"])},highpass=f=250,lowpass=f=7000,volume={P["nivel"]}[sl];'
                f'[vr]{",".join(P["der"])},highpass=f=250,lowpass=f=7000,volume={P["nivel"]}[sr];'
                '[sl][sr]join=inputs=2:channel_layout=stereo[sala];')
        extra, partir = [], 'asplit=4[vc][vl][vr][k]'
    filtro = (f'[1:a]volume={voz_db:.2f}dB,{partir};' + sala +
              '[vc]aformat=channel_layouts=stereo[centro];'
              '[centro][sala]amix=inputs=2:normalize=0[voz];'
              '[k]aformat=channel_layouts=stereo[llave];'
              f'[0:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={musica_db}dB[fondo];'
              f'[fondo][llave]sidechaincompress=threshold=0.04:ratio={ducking}:attack=30:release=400:knee=4[bajo];'
              '[bajo][voz]amix=inputs=2:normalize=0:duration=first[a]')
    mezcla = temporal / 'mezcla.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(render), '-i', str(seca), *extra, '-filter_complex', filtro,
                    '-map', '[a]', '-c:a', 'pcm_s24le', str(mezcla)], check=True)
    total_db = total_lufs - medir_lufs(mezcla)

    # 3 · A total_lufs con una sola ganancia (la voz y la música suben lo mismo: la música sigue debajo),
    # y un limitador a −1 dBFS para los picos; latency=1 descuenta su demora y el audio no se corre.
    # Limita a 192 kHz para ver también los picos entre muestras: a 48 kHz el AAC pasaba de 0 dB
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(render), '-i', str(mezcla),
                    '-filter_complex', f'[1:a]volume={total_db:.2f}dB,aresample=192000,alimiter=limit=0.89:attack=3:release=150:level=false:latency=1,aresample=48000[a]',
                    '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k',
                    '-ar', '48000', str(salida)], check=True)
    print(f'con voz: {salida} (voz {voz_db:+.1f} dB, total {total_db:+.1f} dB)')
    return voz_db, total_db
