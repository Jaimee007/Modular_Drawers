# Integración de Home Assistant

La integración de Home Assistant (búsqueda, retirada de stock, sincronización con InvenTree y la
tarjeta del panel) vive ahora en su propio repositorio:
<https://github.com/Jaimee007/ha-cajonera>.

Se instala desde HACS: en *Repositorios personalizados* añade
`https://github.com/Jaimee007/ha-cajonera` con la categoría *Integración*, instala **Cajonera** y
reinicia Home Assistant. La configuración y la tarjeta (`custom:cajonera-card`) están descritas en el
README de ese repositorio. El diseño de la gestión de inventario sigue en
`docs/09_gestion_inventario.md`.
