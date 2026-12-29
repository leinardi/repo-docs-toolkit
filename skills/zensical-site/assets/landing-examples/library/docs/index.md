---
title: Home
template: home.html
hide: [navigation, toc]
home:
  text: Geometry that streams
  tagline: Typed, streaming geometry for Python. Tile, clip and measure shapes without loading them all.
  actions:
    - { text: Get started, link: getting-started/, primary: true }
    - { text: API reference, link: reference/ }
---

## The same grid, without loading the file

<div class="rdt-pair" markdown>

```python title="With Shapely: every shape in memory"
import json
from shapely import box, from_geojson

with open("parcels.geojson") as file:
    features = json.load(file)["features"]

for feature in features:
    parcel = from_geojson(json.dumps(feature["geometry"]))
    x0, y0, x1, y1 = parcel.bounds
    for x in range(int(x0 // 250), int(x1 // 250) + 1):
        for y in range(int(y0 // 250), int(y1 // 250) + 1):
            cell = box(x * 250, y * 250, (x + 1) * 250, (y + 1) * 250)
            print((x, y), round(parcel.intersection(cell).area, 1))
```

```python title="With tessellate: one shape at a time"
from tessellate import Grid, read_shapes

grid = Grid(cell=250.0)
for shape in read_shapes("parcels.geojson"):
    for tile, part in grid.clip(shape):
        print(tile, round(part.area, 1))
```

</div>

## Memory stays flat, however big the file

1. `read_shapes` parses the file as a stream and yields one shape.
2. `Grid.clip` finds the tiles that the shape touches and cuts it along their edges.
3. You use the parts, and the shape is freed before the next one is read.

## Pick the right tool

| You need | tessellate | Shapely |
| --- | --- | --- |
| Tiles from a file larger than memory | Yes | You write the streaming |
| Buffers, unions and other operations | No | Yes |
| No compiled code | Yes, pure Python | No, it uses GEOS |

## Add it to your project

<div class="rdt-install" markdown>

=== "pip"

    ```sh
    pip install tessellate
    ```

=== "uv"

    ```sh
    uv add tessellate
    ```

</div>

## Where to go next

- Clip your first file: [Getting started](getting-started.md)
- Look up a function or a type: [API reference](reference.md)
