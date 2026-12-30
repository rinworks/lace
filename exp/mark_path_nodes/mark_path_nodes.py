"""Convert one shape to a path and mark its nodes."""

import inkex


SHAPES = (inkex.Rectangle, inkex.Ellipse, inkex.Circle, inkex.Line, inkex.Polyline,
          inkex.Polygon, inkex.PathElement)
LENGTHS = {"x", "y", "width", "height", "rx", "ry", "cx", "cy", "r",
           "x1", "y1", "x2", "y2"}


def as_path(shape):
    """Replace a primitive in place, keeping its presentation and metadata."""
    if isinstance(shape, inkex.PathElement):
        return shape
    if isinstance(shape, inkex.Polyline) and not shape.get("points", "").strip():
        raise inkex.AbortExtension("The selected shape has no points.")

    # inkex silently converts unsupported lengths (e.g. 50%) to zero.
    for key in LENGTHS.intersection(shape.attrib):
        length = inkex.units.parse_unit(shape.get(key))
        if not length or length[1] not in inkex.units.CONVERSIONS:
            raise inkex.AbortExtension("Use absolute lengths or convert to a path first.")

    if isinstance(shape, inkex.Rectangle):
        if min(shape.width, shape.height) <= 0:
            raise inkex.AbortExtension("Select a rectangle with positive width and height.")
        if min(shape.rx, shape.ry) < 0:
            raise inkex.AbortExtension("Rectangle corner radii cannot be negative.")

    if isinstance(shape, (inkex.Circle, inkex.Ellipse)):
        # Match Inkscape's Object to Path (four quarter arcs, not two arcs).
        rx, ry = shape.rxry()
        if min(rx, ry) <= 0:
            raise inkex.AbortExtension("Select a shape with positive radii.")
        path = inkex.PathElement.arc(shape.center, rx, ry, pathonly=True)
    else:
        path = shape.to_path_element()
        if isinstance(shape, inkex.Rectangle) and (shape.rx or shape.ry):
            # inkex leaves zero-length edges where adjacent corner arcs meet.
            path.path = inkex.Path([
                cmd.command for cmd in path.path.proxy_iterator()
                if cmd.letter not in "Ll" or cmd.end_point != cmd.previous_end_point
            ])
    for key, value in shape.attrib.items():
        if key not in LENGTHS and key != "points":
            path.set(key, value)
    path.extend(list(shape))
    return shape.replace_with(path)


def node_positions(path):
    """Collect endpoints, omitting a repeated start node on closed subpaths."""
    nodes = []
    start = 0
    for command in path.proxy_iterator():
        if command.letter in "Mm":
            start = len(nodes)
        if command.letter in "Zz":
            # Some shapes (e.g. ellipses) already drew back to the start.
            if len(nodes) > start + 1 and nodes[-1].is_close(nodes[start], rtol=0):
                nodes.pop()
        else:
            nodes.append(command.end_point)
    return nodes


class MarkPathNodes(inkex.EffectExtension):
    def effect(self):
        if len(self.options.ids) != 1:
            raise inkex.AbortExtension("Select exactly one shape or path.")
        shape = self.svg.getElementById(self.options.ids[0])
        if not isinstance(shape, SHAPES):
            raise inkex.AbortExtension("Select a basic SVG shape or a path.")

        path = as_path(shape)
        nodes = node_positions(path.path)
        if not nodes:
            raise inkex.AbortExtension("The selected path has no nodes.")

        dots = inkex.Group.new("Path nodes", style="fill:#000000;stroke:none")
        path.addnext(dots)
        # Reserve IDs before Inkscape reloads the document in drawing order.
        dots.get_id()
        radius = self.svg.viewport_to_unit("2px")
        for point in nodes:
            center = path.transform.apply_to_point(point)
            dots.add(inkex.Circle.new(center, radius)).get_id()


if __name__ == "__main__":
    MarkPathNodes().run()
