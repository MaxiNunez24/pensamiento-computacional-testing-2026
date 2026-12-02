/**
 * La encuesta de los cursos 2027 (/expo/encuesta/): las opciones, con el código que se guarda y lo que
 * se lee. La usan la página de la encuesta y el panel (para contar). El Worker de los catálogos tiene
 * los mismos códigos en ENCUESTA (worker/catalogos.js): si se agrega uno acá, va también allá.
 */

/**
 * Desde el 19/11 es un solo curso, "Usuaria/o de IA generativa y Programación Web", y la encuesta ya
 * no pregunta cuál: manda siempre CURSO_2027. Se usa el código 'los-dos' (la IA y la web juntas) para
 * que el Worker lo acepte sin cambios y las respuestas viejas de 'ia' o 'web' sigan contando.
 */
export const CURSO_2027 = {
    codigo: 'los-dos',
    texto: 'Usuaria/o de IA generativa y Programación Web',
    detalle: 'Desde cero: primero la IA para estudiar, trabajar y emprender, y después páginas web publicadas en internet',
} as const;

export const CURSOS = [
    { codigo: 'ia', texto: 'Solo IA generativa (respuestas de la Expo)', detalle: '' },
    { codigo: 'web', texto: 'Solo web (respuestas de la Expo)', detalle: '' },
    { codigo: CURSO_2027.codigo, texto: CURSO_2027.texto, detalle: '' },
] as const;

export const DIAS = [
    { codigo: 'lunes', texto: 'Lunes' },
    { codigo: 'martes', texto: 'Martes' },
    { codigo: 'miercoles', texto: 'Miércoles' },
    { codigo: 'jueves', texto: 'Jueves' },
    { codigo: 'viernes', texto: 'Viernes' },
    { codigo: 'sabado', texto: 'Sábado' },
] as const;

/**
 * Lo acordado con el director (30/11): las clases son los viernes sí o sí, y un día más que es lunes o
 * martes. La encuesta pregunta solo ese otro día (se puede marcar los dos); el viernes no se guarda,
 * porque es para todos. DIAS sigue entero para que el panel cuente las respuestas de antes.
 */
/**
 * La encuesta está cerrada desde el 2/12: los días ya los fija el salón (lo ocupan los otros cursos) y
 * se retoma después de la inscripción. Cerrada, la página muestra el aviso con los días y el horario en
 * vez del formulario (el link corto cfp401-ensenada.github.io/encuesta sigue llevando acá).
 */
export const ENCUESTA_ABIERTA = false;

export const DIA_FIJO = 'Viernes';
export const DIAS_A_ELEGIR = DIAS.filter((d) => d.codigo === 'lunes' || d.codigo === 'martes');

/**
 * Los horarios: cada uno es un bloque de una clase entera (3 h 20 min, como las del CFP), que la
 * persona corre a lo largo del día. Se guarda solo cuándo empieza, en minutos desde las 0:00
 * (13:20 → 800). El Worker valida lo mismo (ENCUESTA en worker/catalogos.js).
 */
export const HORARIO = {
    /** cuánto dura una clase, en minutos */
    duracion: 200,
    /** el día va de las 12 a las 20 (lo que se puede en el CFP) */
    desde: 12 * 60,
    hasta: 20 * 60,
    /** se mueve de a 10 minutos */
    paso: 10,
    /** hasta cuántos bloques elige cada persona */
    maximo: 5,
} as const;

/** 800 → "13:20" */
export const hora = (minutos: number) => `${Math.floor(minutos / 60)}:${String(minutos % 60).padStart(2, '0')}`;
/** 800 → "13:20 a 16:40" */
export const franja = (inicio: number) => `${hora(inicio)} a ${hora(inicio + HORARIO.duracion)}`;

/** Una respuesta como la guarda el Worker (claves cortas: van en la metadata de KV, que tiene 1 KB). */
export interface Respuesta {
    /** curso */
    c: string;
    /** días */
    d: string[];
    /** horarios: cuándo empieza cada bloque, en minutos desde las 0:00 */
    h: number[];
    /** fecha, AAAA-MM-DDTHH:MM (UTC) */
    f: string;
    /** nombre, solo con consentimiento */
    n?: string;
    /** WhatsApp, solo con consentimiento */
    w?: string;
    /** comentario */
    k?: string;
}
