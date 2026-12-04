# Battery icon

Our own drawings, 8-bit alpha, row-major:

| file | size | use |
|---|---|---|
| `shell.alpha` | 36 x 20 | battery outline (`IcoBattM_64^s`); source `shell.svg` |
| `bolt.alpha` | 16 x 20 | charging bolt, atlas cell (0, 0) |
| `bolt_mask.alpha` | 16 x 20 | the bolt's outline, cut out of the gauge; atlas cell (16, 0) |
| `gauge.alpha` | 25 x 11 | rounded gauge end; stored inverted in atlas cell (0, 21) as the mask around it |

The atlas (`IcoChargingM_22^s`) is 32 x 32 BC4.
