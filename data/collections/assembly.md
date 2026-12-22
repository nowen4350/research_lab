# Furniture assembly

[assembly-v1](assembly-v1.json) pins product and part hierarchies for six models in the [IKEA 3D Assembly Dataset](https://github.com/IKEA/IKEA3DAssemblyDataset/tree/2c3f453a7ed7e3a056939ecca6a888ccfaf5695c). HTTP ranges fetch only each GLB file's JSON scene header, so the 191 MB of geometry and textures stay upstream. The private archive is 53,459 bytes and includes the upstream README and license.

```sh
just collections refresh --collection assembly-v1 --out .local/assembly-next.json
just collections build --collection assembly-v1
just collections sql --collection assembly-v1 -c "
  SELECT product, base_name, count(*) AS copies FROM base.parts
  WHERE depth>0 GROUP BY ALL ORDER BY product, copies DESC"
```

Refresh downloads. Build and SQL work offline from the cache.

| Table | Rows | Meaning |
| --- | --- | --- |
| `products` | 6 | Article, assembly document number from the PDF filename, part count, and upstream GLB size and Git blob ID |
| `parts` | 216 | One row per scene node, including six product roots at depth 0. Join `parent` to `node` within a product. Offsets are relative to the parent. Sizes are extents along the part's own axes. Both are in metres. |
| `part_materials` | 306 | Rendering materials by part, with triangle counts |

## Interpret with care

- Hierarchy means scene grouping. It does not record which parts touch, fasteners per joint or assembly order. Only the larger EKET cabinet nests parts below the first level.
- `base_name` drops a trailing two or three digit copy number. Seven numeric names occur in two products. Names vary. A dowel is `Wood dowel_101350` in one BEKVÄM model and `101350` in the other, and the four DALFRED legs have separate numbers. Counts describe scene copies. A bill of materials needs separate verification.
- Materials are appearance labels for 3D rendering. They give no mass, composition or supplier. Triangle counts measure mesh detail.
- The two BEKVÄM models are market variants of one stool. Six models cannot represent the IKEA range.
- The lock pins the extracted headers. Transfers check the full GLB size, but Git blob IDs are recorded from the tree without rehashing the skipped geometry.

## License

Inter IKEA Systems B.V. licenses the 3D models under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Use is noncommercial, with attribution, and shared adaptations carry the same terms. This import extracts scene metadata and changes its layout. Keep the archive and database private. The upstream license list names only the GLB and OBJ models, so instruction PDFs and photos are not fetched.

## Battery management components

[batpac-manual-v1](batpac-manual-v1.json) extracts the 29 rows of Table 7.1 on printed page 83 of [Argonne's BatPaC v5.0 manual](https://publications.anl.gov/anlpubs/2022/07/176234.pdf). The bmu_components table records 2022 model assumptions for reference cost in dollars per unit, annual volume basis, cost scaling exponent parameter p, fixed count, per-ASIC coefficient, signed offset and vehicle multiplier. See equations 7.3 and 7.4 before calculating quantities or prices. These values describe one subsystem and cannot establish a supplier, a current price or a complete battery design.

```sh
just collections sql --collection batpac-manual-v1 -c 'SELECT count(*) FROM base.bmu_components'
```

The [BatPaC workbook](https://www.anl.gov/cse/electrochemical-chemical-TEA/BatPaC) requires registration. We imported only the published manual and did not execute any macros.
