# Sitio web de Neltume Robotics

Este repositorio ahora alberga la primera versión del sitio web del equipo **Neltume Robotics**, pensado para compartir nuestra misión, logros y próximos proyectos WRO Senior.

## Estructura del proyecto

```
web/
├── index.html          # Página principal con todas las secciones del sitio
└── assets/
    ├── css/styles.css  # Estilos base y componentes
    ├── js/main.js      # Interacciones ligeras (menú móvil, año dinámico)
    └── img/            # Carpeta disponible para imágenes y recursos gráficos
```

## Cómo ver el sitio

Tienes dos formas rápidas de abrir la web:

1. **Abrir el archivo directamente**
   - Navega a la carpeta `web/` y haz doble clic sobre `index.html` (o ábrelo con tu navegador favorito). Esto funciona bien para una vista rápida desde Windows, macOS o Linux.

2. **Levantar un servidor local (recomendado para desarrollo)**
   - Instala cualquier servidor HTTP simple (por ejemplo, el incluido en Python):

     ```bash
     python -m http.server 8000
     ```

   - Abre el navegador en [http://localhost:8000/web/](http://localhost:8000/web/) para visualizar el sitio.

El HTML está organizado en secciones principales (`hero`, `mission`, `programs`, `achievements`, `team`, `resources`, `contact`) para que puedas personalizar cada bloque fácilmente. Los estilos usan CSS moderno con variables y `grid`, y el JavaScript únicamente gestiona el menú responsive y el año del pie de página.

## Próximos pasos sugeridos

- Reemplazar los textos de ejemplo con la información oficial del equipo.
- Añadir fotografías del robot, integrantes y actividades en `web/assets/img/`.
- Incluir un formulario real conectado a un servicio de correo o planilla.
- Traducir la página al inglés si se desea compartir con equipos internacionales.
