// El motor (motor.min.js) deja todo en window.Motor; las escenas del curso lo importan como
// "motor-animaciones". El importmap de la página manda ese import acá.
const M = window.Motor;
export const { caja, texto, camara, registrar, contador, flecha, linea, circulo, imagen } = M;
export default M;
