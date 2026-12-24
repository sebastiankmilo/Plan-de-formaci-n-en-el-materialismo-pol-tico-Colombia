# Secretaría de formación — página web

- `index.html`: página interactiva (mapa-grafo de la ruta y lecturas por semestre). Es la que se sirve.
- `datos/`: los datos están fragmentados por semestre, igual que en la página.
  - `semestres.json`: índice con el orden de los archivos.
  - `semestre-1.json` … `semestre-8.json`: un semestre y sus libros.
  - `actualizar_respaldo.py`: regenera la copia incrustada que lleva `index.html`.
- `../propuesta-base-de-formacion.html`: redirección a `index.html` para enlaces antiguos.
- `../recursos/`: vista previa de la página.

`index.html` lleva además un bloque `DATOS-RESPALDO` con una copia de los JSON. Se usa automáticamente si la página no puede leer los archivos (doble clic, o vistas previas que no resuelven rutas relativas).

## Editar

Cambia el JSON del semestre correspondiente (`datos/semestre-N.json`). Si la carpeta se sirve por HTTP, la página usa esos JSON directamente al recargar.

Si abres `index.html` con doble clic o en una vista previa, se usa la copia incrustada: después de editar un JSON ejecuta `python3 datos/actualizar_respaldo.py` para actualizarla (o sirve la carpeta con `python3 -m http.server`).

## Campos de un semestre

```json
{
  "id": 1,
  "nivel": "Básico",
  "paginas": 452,
  "paginas_semana": 28,
  "semanas": 16,
  "archivo": "semestre-1.json",
  "libros": [
    {
      "id": "s1-0",
      "titulo": "…",
      "autor": "…",
      "pilar": "filosofia",
      "paginas": 50,
      "rango": "1–50",
      "modalidad": "Troncal",
      "detalle": "…",
      "objetivo": "…",
      "pendiente": false
    }
  ]
}
```

`pilar` es uno de: `filosofia`, `historia`, `politologia`, `economia`. `pendiente` es opcional. `paginas` es el total de páginas de la lectura (no el número de la última página). `rango` es el tramo que se lee en ese semestre, con formato «desde–hasta» (p. ej. `"19–86"`): si `paginas` es 68, `rango` dice de la página 19 a la 86. Puede quedar `""` cuando la propuesta solo indica capítulos, secciones o preguntas sin números de página; las lecturas de «Libro completo» llevan `1–N`. `paginas: 0` se muestra como lectura de consulta y no suma a la carga.
