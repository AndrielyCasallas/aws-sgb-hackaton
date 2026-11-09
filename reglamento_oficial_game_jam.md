# REGLAMENTO OFICIAL — GAME JAM WEB (AWS SBG DE LA SALLE)

## 1. Información General y Fechas
* **Fecha y hora:** Viernes 6 de noviembre, de 2:00 p. m. a 6:00 p. m. (¡Una jam exprés de 4 horas de pura adrenalina y enfoque!).
* **Modalidad:** Presencial.
* **Plataforma de entrega:** Los juegos deben desarrollarse obligatoriamente con tecnologías web y entregarse mediante un enlace funcional que corra directo en el navegador (ej. WebGL, HTML5/JS, Canvas, Phaser, etc.).
* **Costo:** 100% gratuita.

## 2. Participación
* **Elegibilidad:** Abierto a entusiastas del desarrollo, estudiantes y creadores que asistan de forma presencial al evento.
* **Modalidad:** **Estrictamente individual.** Cada participante crea su propio videojuego desde cero durante el tiempo establecido.

## 3. Normas de Desarrollo y Uso de Inteligencia Artificial (IA)
* **Libertad total de herramientas:** Al ser una jam sin restricciones técnicas, **se permite y fomenta el uso total de Inteligencia Artificial** como asistente de código, generación temporal de assets o redacción.
* **Motores y tecnologías:** Puedes usar cualquier framework, motor o librería compatible con la web.
* **Recursos externos:** Está permitido utilizar assets de terceros, librerías de audio o código preexistente, siempre y cuando tengas los derechos o sean de uso libre, y se mencionen en los créditos del juego.
* **Propiedad Intelectual:** Los participantes conservan el 100% de la propiedad intelectual de los juegos creados durante la jam.

## 4. Criterios de Evaluación
Cada jurado calificará cada criterio de **1.0 a 10.0**, permitiendo una cifra decimal.
La nota mínima es 1.0 y la máxima es 10.0. El puntaje total máximo es 40.0.

1. **Jugabilidad y diversión:** ¿Qué tan entretenido es el juego y qué tan bien responden sus controles?
2. **Creatividad e innovación:** ¿Qué tan original es la idea, la mecánica o la forma de resolver el reto?
3. **Diseño y estética:** Coherencia visual, dirección artística, interfaz y presentación.
4. **Ejecución técnica y web:** Rendimiento, estabilidad y funcionamiento correcto en el navegador dentro del tiempo límite.

El puntaje de cada proyecto se calcula como el promedio de las evaluaciones recibidas.
En caso de empate, se prioriza el proyecto registrado primero y, como segundo desempate,
el identificador del proyecto en orden ascendente.

## 5. Categorías y Premios Oficiales

Las categorías se calculan automáticamente a partir de las evaluaciones:

Cada proyecto puede ganar **una sola categoría**. Las categorías se resuelven en
el orden mostrado; cuando un proyecto gana una categoría, queda excluido de las
siguientes. Así se garantiza que los reconocimientos se repartan entre
proyectos diferentes.

### 🏆 Mejor Videojuego — Premio principal
Se entrega al proyecto con el mayor promedio en el puntaje total acumulado de todas las categorías.
* 1 Desk Mat
* 1 Gorra negra
* Stickers Kiro

### ✨ Juego Más Creativo
Se entrega al proyecto con el mayor promedio en **creatividad, innovación y traducción mecánica del problema técnico asignado**.
* 1 Gorra negra
* 1 Cartuchera
* Stickers AWS/Kiro

### 🎮 Mejor Experiencia de Juego
Se entrega al proyecto con el mayor promedio en **jugabilidad, diversión e interactividad**.
* 1 Desk Mat
* 1 Fidget cube
* Stickers

### 🎨 Mejor Diseño
Se entrega al proyecto con el mayor promedio en **diseño, estética y coherencia visual del entorno web**.
* 1 cartuchera.

### ⚙️ Mejor Ejecución Técnica y Web
Se entrega al proyecto con el mayor promedio en **ejecución técnica y estabilidad web**, incluyendo cero errores en consola y despliegue impecable en Itch.io.

### 🎁 Premio sorpresa
* 1 fidget cube.

El premio sorpresa es una distinción especial definida por la organización y no
forma parte del ranking automático.

## 6. Publicación de resultados

El administrador puede consultar el endpoint:

```text
GET /api/v1/projects/winners
```

La ruta requiere `X-API-Key`, un JWT válido y rol `admin`. Devuelve una entrada
por categoría, el proyecto ganador y su puntaje. Si una categoría todavía no
tiene proyectos elegibles, devuelve `project: null`.

Los participantes solo pueden consultar sus propios resultados mediante la vista
**Mi proyecto**.