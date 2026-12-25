# Cobertura de boletines autonómicos, provinciales y webs de empleo

Estado a 5 de diciembre de 2026, tras la primera carga. Los datos están en `data/publicaciones/<boletin>-AAAA.csv`, con las mismas columnas que los del BOE (la columna `boletin` dice de dónde viene cada fila). Se actualizan cada día a las 09:20 UTC, con una tarea por boletín en GitHub Actions.

Se guardan solo las publicaciones de empleo público: convocatorias, bases, listas de admitidos, tribunales, resultados, nombramientos que cierran un proceso, ofertas de empleo público y bolsas.

## Publicaciones recogidas (2021 a hoy)

| Boletín | Ámbito | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Total | Con entidad |
|---|---|---|---|---|---|---|---|---|---|
| CIDO (DOGC y BOP de Cataluña) | Cataluña | 21.655 | 40.091 | 28.662 | 30.283 | 29.567 | 28.628 | 178.886 | 94,5 % |
| BOCM | Madrid (autonómico y local) | 4.780 | 6.068 | 5.548 | 6.099 | 5.781 | 5.539 | 33.815 | 94,9 % |
| DOGV | Comunitat Valenciana | 3.342 | 3.761 | 4.217 | 4.711 | 3.982 | 3.530 | 23.543 | 98,8 % |
| BOJA | Andalucía | en curso | 4.466 | 3.875 | 2.889 | 2.620 | 2.814 | 16.664 | 100 % |
| BOIB | Illes Balears (también local) | 1.564 | 2.198 | 2.178 | 3.081 | 3.571 | 2.657 | 15.249 | 95,2 % |
| BOCYL | Castilla y León | 2.153 | 4.196 | 3.232 | 2.590 | 2.649 | en curso | 15.053 | 99,1 % |
| DOG | Galicia | 1.691 | 2.193 | 2.603 | 2.627 | 2.570 | en curso | 12.227 | 99,4 % |
| BOP Badajoz | Badajoz | 700 | 1.529 | 2.144 | 1.733 | 942 | 892 | 7.940 | 97,8 % |
| DOE | Extremadura | 796 | 1.431 | 1.255 | 1.155 | 1.100 | 904 | 6.641 | 96,9 % |
| BOP Córdoba | Córdoba | 657 | 1.175 | 1.460 | 1.465 | 780 | 762 | 6.299 | 99,8 % |
| BOC | Canarias | 683 | 960 | 1.055 | 1.132 | 807 | 713 | 5.350 | 99,5 % |
| BON | Navarra (también local) | 848 | 1.819 | 1.385 | 1.258 | en curso | en curso | 5.310 | 98,1 % |
| BOR | La Rioja (también local) | 680 | 811 | 784 | 1.134 | 877 | 777 | 5.063 | 98,5 % |
| DOCM | Castilla-La Mancha | en curso | 304 | 939 | 1.268 | 1.066 | 897 | 4.474 | 99,6 % |
| BOP Granada | Granada | sin datos | sin datos | sin datos | 871 | 1.140 | 1.051 | 3.062 | 97,3 % |
| BOP A Coruña | A Coruña | 582 | 492 | en curso | en curso | en curso | en curso | 1.074 | 99,7 % |
| BOME | Melilla | 171 | 161 | 130 | 164 | 171 | 269 | 1.066 | 99,0 % |
| BOG | Gipuzkoa | 542 | 496 | en curso | en curso | en curso | en curso | 1.038 | 98,1 % |
| BOA | Aragón | 589 | en curso | en curso | en curso | en curso | en curso | 589 | 96,4 % |
| Webs propias | Fundaciones, empresas y otros entes | | | | | | 687 | 687 | 100 % |

Total: 344.030 publicaciones de 4.895 entidades distintas, sin contar el BOE (59.100). «En curso» quiere decir que la segunda pasada, ya lanzada, está completando ese tramo. «Con entidad» es el porcentaje de publicaciones asignadas a una entidad del inventario.

## Lo que falta y por qué

- **Sin acceso automático**: BORM (Murcia) pide un captcha. BOPV (País Vasco) solo da el sumario con JavaScript y un RSS del último número. No responden a los servidores de GitHub los boletines de Asturias (BOPA), Cantabria y Ceuta, ni los BOP de Valencia y Zaragoza. Rechazan el acceso (403) los BOP de Alicante y Jaén, el de Bizkaia tiene un muro anti-robots y el de Ciudad Real un certificado roto.
- **BOP pendientes**: de los 41 provinciales hay 5 hechos, más los catalanes, que llegan por CIDO, y los uniprovinciales, que van en su diario autonómico (Madrid, Baleares, Navarra, La Rioja). Los siguientes por volumen son Sevilla, Málaga, Tenerife, Las Palmas, Toledo, Castellón, Cádiz y Cáceres: sus portales responden, pero cada uno necesita su propio lector.
- **BOP Granada antes de 2024**: el buscador del portal solo sirve boletines desde 2024.
- **Webs de empleo**: solo unas 730 entidades instrumentales tienen web conocida, y de empresas y fundaciones son unas 250. Para las demás no tenemos dirección. Lo que se lee de las webs solo tiene fecha cuando la página la muestra junto a la oferta. Si no la muestra, se usa la fecha en que se vio por primera vez.
- **Duplicados**: una misma convocatoria local suele salir en su BOP o diario y luego, en extracto, en el BOE. Ahora mismo se guardan las dos y no se fusionan.
