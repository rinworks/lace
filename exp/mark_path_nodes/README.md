# Mark Path Nodes

Copy `mark_path_nodes.inx` and `mark_path_nodes.py` to the same folder under
User extensions (see [extension locations](../README.md)). Restart Inkscape.

Open [shapes.svg](../svgs/shapes.svg), select the red rectangle and choose
**Extensions → Modify Path → Mark Path Nodes**. The rectangle becomes a path
with four dots at its corners. Delete the **Path nodes** group to remove just
the dots. Undo the effect to recover the original rectangle.

Select one rectangle, circle, ellipse, line, polyline, polygon or path at a
time. For other objects or relative dimensions such as `50%`, use Inkscape's
**Path → Object to Path** first. The dots are a snapshot. They do not follow
later edits to the path.

## Observations

- The path command iterator resolves relative coordinates. Only endpoints
  count, so the grey Bézier curve in the sample has two dots. Closing a path
  adds no dot, even when the last segment already ends at the start.
- In inkex 1.4 the default circle conversion produces two arcs. Using
  `PathElement.arc` gives four quarter arcs, matching the node positions
  produced by Inkscape's **Object to Path** for circles and ellipses.
- The dots sit next to the path in the same parent. Applying the object's
  transform to their centers keeps them aligned without scaling their 2 px
  radius. A transform on the parent still affects both the path and the dots.
- Converting a primitive changes its element type. An ID, class or inline
  style stays with the path, but a CSS rule targeting only `rect`, for
  example, will no longer match. Relative lengths that inkex would read as
  zero are rejected before conversion.
- Inkscape can assign an unnamed dot the ID of a later object when loading
  the result. Giving the group and dots unique IDs prevents that collision.

## Tests

From this directory, run `python -m unittest -v test_mark_path_nodes` with
inkex on the Python path. The tests use the eight objects in the sample and
small SVGs for transforms, subpaths and unsupported selections.
