/**
 * La clase de hoy, para el checklist del profe en /clase/ (src/pages/clase.astro).
 *
 * Se reemplaza entero antes de cada clase: la página no cambia, solo estos datos. Lo tildado se
 * guarda en el navegador con la fecha, así una clase nueva arranca sin nada marcado.
 *
 * - `minutos` de cada bloque: la página calcula a qué hora debería arrancar cada uno, desde `inicio`.
 * - `ancla`: el id de la sección o el ejercicio dentro de la lección (los ejercicios son `ej-<título>`).
 * - `nota`: lo que conviene decir o recordar en ese punto, en chiquito debajo.
 */

export interface Item {
    texto: string;
    nota?: string;
    ancla?: string;
    link?: string;
    fundamental?: boolean;
}

export interface Bloque {
    titulo: string;
    minutos: number;
    items: Item[];
}

export interface Clase {
    fecha: string;          // 2026-11-18: la clave con que se guarda lo tildado
    dia: string;            // lo que se muestra
    titulo: string;
    leccion: string;        // ruta de la lección, sin la base (ej. 'clases/de-vuelta-al-sistema/')
    inicio: string;         // hora de arranque, para el horario de cada bloque
    antes: Item[];          // lo que hay que tener listo antes de empezar (sin horario)
    bloques: Bloque[];
    despues: Item[];        // lo que queda para después de la clase
}

const EDITOR_CATALOGO = 'https://cfp401-ensenada.github.io/catalogos/editar/';

const TKINTER_I = 'https://maxinunez24.github.io/pensamiento-computacional-testing-2026/ejercicios/mas-alla/tkinter/';

export const CLASE: Clase = {
    fecha: '2026-12-02',
    dia: 'Miércoles 2/12',
    titulo: 'Tu programa de escritorio: pestañas y un .exe (última clase, con picnic)',
    leccion: 'mas-alla/tkinter-2/',
    inicio: '13:20',
    antes: [
        { texto: 'Llevar el cable HDMI de 5 metros' },
        { texto: 'Abrir la lección en el proyector', link: 'leccion' },
        { texto: 'Abrir Tkinter I en otra pestaña', link: TKINTER_I, nota: 'Para terminar la lista de presentes, que quedó pendiente.' },
        { texto: '¿Hay internet en el CFP?', nota: 'Hace falta para py -m pip install pyinstaller (una vez por compu).' },
        { texto: 'Probar pip install pyinstaller en una compu del CFP antes de que lleguen', nota: 'Si pide permisos de administrador: py -m pip install --user pyinstaller.' },
        { texto: 'Arrancar la grabación (OBS) y chequear que la imagen se mueva' },
        { texto: 'Tomar asistencia' },
    ],
    bloques: [
        {
            titulo: '💬 Arranque',
            minutos: 10,
            items: [
                { texto: 'Hoy: la lista de presentes se convierte en un programa con doble clic, como el Bot SiGeS', nota: 'Se lo llevan en un pendrive o por Drive, y anda sin Python ni VS Code.' },
                { texto: 'Dudas de las clases anteriores', nota: 'SQLite, Testing y las clases nuevas de Para ir más allá quedan para casa.' },
            ],
        },
        {
            titulo: '🪟 Terminar Tkinter I',
            minutos: 40,
            items: [
                { texto: 'Repasar rápido: ventana, botón con command (sin paréntesis), Entry y .get()', link: TKINTER_I },
                { texto: 'Manos a la obra: la lista de presentes, paso a paso', link: TKINTER_I + '#manos-a-la-obra-la-lista-de-presentes', fundamental: true, nota: 'Los cinco pasos, ejecutando después de cada uno.' },
                { texto: 'Ordenarlo con una clase (el contador)', link: TKINTER_I + '#ordenarlo-con-una-clase', nota: 'Es la forma del programa completo de Tkinter II.' },
            ],
        },
        {
            titulo: '🧺 Picnic',
            minutos: 30,
            items: [{ texto: 'Pastafrolas y algo para tomar' }],
        },
        {
            titulo: '🖥️ Pestañas, tabla y archivo',
            minutos: 40,
            items: [
                { texto: 'El problema: la preceptora quiere doble clic, no VS Code', ancla: 'el-problema' },
                { texto: 'ttk: comparar los dos botones', ancla: 'ttk-que-se-vea-como-windows' },
                { texto: 'Pestañas con ttk.Notebook', ancla: 'pestañas', fundamental: true },
                { texto: 'Chequeo: dónde aparece', ancla: 'ej-chequeo-donde-aparece' },
                { texto: 'Una tabla (Treeview) y la hora con datetime', ancla: 'una-tabla' },
                { texto: 'Guardar y abrir (filedialog y CSV)', ancla: 'guardar-y-abrir', nota: 'Punto y coma y utf-8-sig: si no, Excel en castellano lo abre mal.' },
                { texto: 'El programa completo: copiarlo y probarlo todo', ancla: 'el-programa-completo', fundamental: true, nota: 'Agregar con el botón y con Enter, quitar, guardar, cerrar, abrir.' },
            ],
        },
        {
            titulo: '📦 El .exe',
            minutos: 35,
            items: [
                { texto: 'py -m pip install pyinstaller', ancla: '1-instalar-pyinstaller' },
                { texto: 'py -m PyInstaller --onefile --windowed --name Presentes presentes.py', ancla: '2-armar-el-exe', fundamental: true, nota: 'En la compu del profe tarda unos 20 segundos; en las del CFP, hasta un minuto.' },
                { texto: 'Abrir dist/ y hacer doble clic en Presentes.exe', ancla: '3-dónde-quedó', nota: 'Si aparece "Windows protegió su PC": Más información → Ejecutar de todas formas.' },
                { texto: 'Chequeo: qué te llevás', ancla: 'ej-chequeo-que-te-llevas' },
                { texto: 'Llevárselo: pendrive, o un .zip por Drive o WhatsApp' },
            ],
        },
        {
            titulo: '🛠️ Tu propio programa',
            minutos: 30,
            items: [
                { texto: 'Cada uno piensa qué programa le serviría y lo dibuja en papel', ancla: 'tu-propio-programa', nota: 'Cuántas pestañas, qué hace la persona en cada una, qué columnas tiene la tabla.' },
                { texto: 'Arrancar: la ventana con las pestañas vacías', nota: 'Lo que no se termina, queda para casa.' },
            ],
        },
        {
            titulo: '📌 Cierre del año',
            minutos: 15,
            items: [
                { texto: 'Lo que queda en la plataforma para seguir en casa', nota: 'Para ir más allá: Tkinter, APIs, numpy, pandas, matplotlib, yfinance, openpyxl. Todo asincrónico.' },
                { texto: 'Avisar: inscripciones 2027 el viernes 4/12 (Usuaria/o de IA generativa y Programación Web, desde cero)', nota: 'Viernes de 13:20 a 16:40 y lunes o martes a confirmar. Requisitos: 2 fotocopias del DNI, mayores de 16. Que lo pasen.' },
                { texto: 'Gracias por el año 🎉' },
            ],
        },
    ],
    despues: [
        { texto: 'Mandar el mensaje de WhatsApp con el link a Tkinter II y el video del curso 2027' },
        { texto: 'Contar cómo salió, para la bitácora' },
    ],
};
