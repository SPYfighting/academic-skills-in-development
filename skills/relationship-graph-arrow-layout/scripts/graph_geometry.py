#!/usr/bin/env python3
"""Deterministic canvas-bounded, node-avoiding routes for the graph Skill."""
from __future__ import annotations

import math


def _clean(points):
    out = []
    for point in points:
        pair = [float(point[0]), float(point[1])]
        if not out or pair != out[-1]:
            out.append(pair)
    return out


def _segment_intersects_rect(start, end, rect):
    """Liang-Barsky intersection with a rectangle interior, not its boundary."""
    x0, y0, x1, y1 = rect
    x0, y0, x1, y1 = x0 + 2, y0 + 2, x1 - 2, y1 - 2
    if x0 >= x1 or y0 >= y1:
        return False
    dx, dy = end[0] - start[0], end[1] - start[1]
    low, high = 0.0, 1.0
    for p, q in ((-dx, start[0] - x0), (dx, x1 - start[0]),
                 (-dy, start[1] - y0), (dy, y1 - start[1])):
        if abs(p) < 1e-12:
            if q < 0:
                return False
            continue
        ratio = q / p
        if p < 0:
            low = max(low, ratio)
        else:
            high = min(high, ratio)
        if low > high:
            return False
    return True


def route_errors(points, nodes, width, height):
    errors = []
    if len(points) < 2:
        return ["route has fewer than two points"]
    for x, y in points:
        if not (0 <= x <= width and 0 <= y <= height):
            errors.append("route point is outside the canvas")
    for start, end in zip(points, points[1:]):
        if math.dist(start, end) <= 1e-6:
            errors.append("route contains a zero-length segment")
        for node in nodes:
            rect = (node["x"], node["y"], node["x"] + node["width"], node["y"] + node["height"])
            if _segment_intersects_rect(start, end, rect):
                errors.append("route enters node " + node["id"])
    return errors


def _port_coordinates(node, side, offset):
    """Resolve a stable side/fraction port against the current node geometry."""
    if side not in {"left", "right", "top", "bottom"}:
        raise ValueError("port side must be left, right, top, or bottom")
    if isinstance(offset, bool) or not isinstance(offset, (int, float)) or not 0 <= float(offset) <= 1:
        raise ValueError("port offset must be a number between 0 and 1")
    offset = float(offset)
    x, y = float(node["x"]), float(node["y"])
    width, height = float(node["width"]), float(node["height"])
    if width <= 0 or height <= 0:
        raise ValueError("port node geometry must have positive width and height")
    if side == "left":
        return [x, y + height * offset]
    if side == "right":
        return [x + width, y + height * offset]
    if side == "top":
        return [x + width * offset, y]
    return [x + width * offset, y + height]


def _new_port(edge, role, node, point):
    distances = {
        "left": abs(float(point[0]) - node["x"]),
        "right": abs(float(point[0]) - (node["x"] + node["width"])),
        "top": abs(float(point[1]) - node["y"]),
        "bottom": abs(float(point[1]) - (node["y"] + node["height"])),
    }
    side = min(distances, key=distances.get)
    if side in {"left", "right"}:
        offset = (float(point[1]) - node["y"]) / node["height"]
    else:
        offset = (float(point[0]) - node["x"]) / node["width"]
    coordinates = _port_coordinates(node, side, offset)
    return {"id": f"{edge['id']}:{role}", "node_id": node["id"], "side": side,
            "offset": offset, "x": coordinates[0], "y": coordinates[1]}


def _attach_ports(route, nodes):
    points = route["points"]
    route["source_port"] = _new_port(route, "source", nodes[route["source"]], points[0])
    route["target_port"] = _new_port(route, "target", nodes[route["target"]], points[-1])


def synchronize_ports(layout):
    """Move route endpoints with their nodes; never change edge source/target.

    Intermediate waypoints and labels are deliberately left unchanged. The caller
    must still run review_layout so a move that creates a collision cannot pass.
    """
    nodes = {node["id"]: node for node in layout.get("nodes", [])}
    for edge in layout.get("edges", []):
        points = edge.get("points", [])
        if len(points) < 2:
            raise ValueError(f"edge {edge.get('id')}: cannot synchronize a route with fewer than two points")
        for role, key in (("source", "source_port"), ("target", "target_port")):
            port = edge.get(key)
            if not isinstance(port, dict):
                raise ValueError(f"edge {edge.get('id')}: {key} is missing")
            expected_node = edge.get(role)
            if port.get("node_id") != expected_node or expected_node not in nodes:
                raise ValueError(f"edge {edge.get('id')}: {key} is not bound to {role} node {expected_node}")
            coordinates = _port_coordinates(nodes[expected_node], port.get("side"), port.get("offset"))
            port["x"], port["y"] = coordinates
            points[0 if role == "source" else -1] = list(coordinates)
        if edge.get("source") == edge.get("target") and points[0] == points[-1]:
            raise ValueError(f"edge {edge.get('id')}: self-loop source and target ports must be distinct")
    return layout


def _same_point(first, second):
    return (isinstance(first, (list, tuple)) and isinstance(second, (list, tuple)) and
            len(first) == 2 and len(second) == 2 and
            all(isinstance(value, (int, float)) and not isinstance(value, bool) for value in list(first) + list(second)) and
            math.dist(first, second) <= 1e-6)


def _port_errors(edge, nodes):
    errors = []
    edge_id = edge.get("id")
    points = edge.get("points", [])
    for role, key in (("source", "source_port"), ("target", "target_port")):
        port = edge.get(key)
        if not isinstance(port, dict):
            errors.append(f"edge {edge_id}: {key} is missing")
            continue
        expected_node = edge.get(role)
        if port.get("node_id") != expected_node:
            errors.append(f"edge {edge_id}: {key} node_id does not match {role} {expected_node}")
            continue
        if expected_node not in nodes:
            errors.append(f"edge {edge_id}: {key} refers to missing {role} node {expected_node}")
            continue
        if port.get("id") != f"{edge_id}:{role}":
            errors.append(f"edge {edge_id}: {key} has an unstable or mismatched port id")
        try:
            coordinates = _port_coordinates(nodes[expected_node], port.get("side"), port.get("offset"))
        except (KeyError, TypeError, ValueError) as exc:
            errors.append(f"edge {edge_id}: invalid {key}: {exc}")
            continue
        stored = [port.get("x"), port.get("y")]
        if not _same_point(stored, coordinates):
            errors.append(f"edge {edge_id}: {key} coordinates are stale for node {expected_node}")
        if len(points) < 2:
            continue
        endpoint = points[0] if role == "source" else points[-1]
        if not _same_point(endpoint, coordinates):
            errors.append(f"edge {edge_id}: {role} route endpoint is detached from {key}")
    if edge.get("source") == edge.get("target") and len(points) >= 2 and _same_point(points[0], points[-1]):
        errors.append(f"edge {edge_id}: self-loop endpoints must use distinct ports")
    return errors


def label_box(position, label):
    width = max(24.0, 8.0 * len(str(label)) + 16.0)
    height = 22.0
    return [position["x"] - width / 2, position["y"] - height / 2,
            position["x"] + width / 2, position["y"] + height / 2]


def _overlap(first, second):
    return not (first[2] <= second[0] or first[0] >= second[2] or
                first[3] <= second[1] or first[1] >= second[3])


def review_layout(layout):
    """Errors are geometric invariants; overlaps remain non-blocking warnings."""
    errors, warnings = [], []
    width, height = int(layout["canvas"]["width"]), int(layout["canvas"]["height"])
    nodes = layout.get("nodes", [])
    nodes_by_id = {node.get("id"): node for node in nodes if isinstance(node, dict)}
    for node in nodes:
        if node["x"] < 0 or node["y"] < 0 or node["x"] + node["width"] > width or node["y"] + node["height"] > height:
            errors.append("node is outside the canvas: " + node["id"])
    labels = []
    routes = []
    seen_routes = {}
    for edge in layout.get("edges", []):
        points = edge.get("points", [])
        route_key = repr(points)
        if route_key in seen_routes:
            errors.append(f"edge {edge.get('id')}: route duplicates edge {seen_routes[route_key]}")
        else:
            seen_routes[route_key] = edge.get("id")
        errors.extend(f"edge {edge.get('id')}: {item}" for item in route_errors(points, nodes, width, height))
        errors.extend(_port_errors(edge, nodes_by_id))
        routes.append((edge.get("id"), points))
        if not edge.get("label"):
            continue
        position = edge.get("label_position")
        if not isinstance(position, dict):
            errors.append(f"edge {edge.get('id')}: label_position is missing")
            continue
        box = label_box(position, edge["label"])
        stored_box = edge.get("label_bbox")
        if stored_box is None:
            errors.append(f"edge {edge.get('id')}: label_bbox is missing")
        elif (not isinstance(stored_box, (list, tuple)) or len(stored_box) != 4 or
              any(not isinstance(value, (int, float)) or isinstance(value, bool) for value in stored_box)):
            errors.append(f"edge {edge.get('id')}: stored label_bbox must contain four numbers")
        elif any(abs(float(a) - float(b)) > 1e-6 for a, b in zip(stored_box, box)):
            errors.append(f"edge {edge.get('id')}: stored label_bbox does not match label_position")
        if box[0] < 0 or box[1] < 0 or box[2] > width or box[3] > height:
            errors.append(f"edge {edge.get('id')}: label bbox is outside the canvas")
        for node in nodes:
            node_box = [node["x"], node["y"], node["x"] + node["width"], node["y"] + node["height"]]
            if _overlap(box, node_box):
                warnings.append(f"edge {edge.get('id')}: label overlaps node {node['id']}")
        for other_id, other_box in labels:
            if _overlap(box, other_box):
                warnings.append(f"edge {edge.get('id')}: label overlaps edge {other_id} label")
        for other_id, other_points in routes:
            for start, end in zip(other_points, other_points[1:]):
                if _segment_intersects_rect(start, end, box):
                    warnings.append(f"edge {edge.get('id')}: label intersects connector {other_id}")
        labels.append((edge.get("id"), box))
    return errors, list(dict.fromkeys(warnings))


def _self_loop_candidates(source, lane):
    offset = max(24, 44 + lane * 24)
    right, left = source["x"] + source["width"] + offset, source["x"] - offset
    top = source["y"] - offset
    bottom = source["y"] + source["height"] + offset
    midx = source["x"] + source["width"] * 0.65
    midy = source["y"] + source["height"] * 0.35
    return [
        ("self_loop", _clean([[source["x"] + source["width"], midy], [right, midy], [right, top], [midx, top], [midx, source["y"]]]), {"x": (right + midx) / 2, "y": top - 14, "anchor": "middle"}),
        ("self_loop", _clean([[source["x"], midy], [left, midy], [left, top], [midx, top], [midx, source["y"]]]), {"x": (left + midx) / 2, "y": top - 14, "anchor": "middle"}),
        ("self_loop", _clean([[midx, source["y"] + source["height"]], [midx, bottom], [right, bottom], [right, midy], [source["x"] + source["width"], midy]]), {"x": (right + midx) / 2, "y": bottom + 14, "anchor": "middle"}),
    ]


def _direct_candidate(edge, source, target, orientation, delta):
    if delta != 1:
        return None
    if orientation == "LR":
        start = [source["x"] + source["width"], source["y"] + source["height"] / 2]
        end = [target["x"], target["y"] + target["height"] / 2]
        mid = [(start[0] + end[0]) / 2, start[1], (start[0] + end[0]) / 2, end[1]]
    elif orientation == "RL":
        start = [source["x"], source["y"] + source["height"] / 2]
        end = [target["x"] + target["width"], target["y"] + target["height"] / 2]
        mid = [(start[0] + end[0]) / 2, start[1], (start[0] + end[0]) / 2, end[1]]
    elif orientation == "TB":
        start = [source["x"] + source["width"] / 2, source["y"] + source["height"]]
        end = [target["x"] + target["width"] / 2, target["y"]]
        mid = [start[0], (start[1] + end[1]) / 2, end[0], (start[1] + end[1]) / 2]
    else:
        start = [source["x"] + source["width"] / 2, source["y"]]
        end = [target["x"] + target["width"] / 2, target["y"] + target["height"]]
        mid = [start[0], (start[1] + end[1]) / 2, end[0], (start[1] + end[1]) / 2]
    points = _clean([start, [mid[0], mid[1]], [mid[2], mid[3]], end])
    if orientation in {"TB", "BT"}:
        label_width = 8 * len(edge.get("label", "")) + 16
        label = {"x": points[1][0] + label_width / 2 + 10, "y": points[1][1], "anchor": "middle"}
    else:
        label = {"x": points[1][0], "y": points[1][1] - 14, "anchor": "middle"}
    return ("forward", points, label)


def _channel_candidates(edge, source, target, orientation, delta, lane, edge_count, width, height, margin):
    preferred = "top" if delta >= 0 else "bottom"
    if orientation in {"LR", "RL"}:
        sides = [preferred, "bottom" if preferred == "top" else "top"]
    else:
        sides = ["left", "right"] if delta >= 0 else ["right", "left"]
    candidates = []
    for side in sides:
        for lane_index in range(edge_count + 2):
            offset = lane_index * 24 + lane * 24
            if side in {"top", "bottom"}:
                channel = margin / 2 + offset if side == "top" else height - margin / 2 - offset
                start = [source["x"] + source["width"] / 2, source["y"] if side == "top" else source["y"] + source["height"]]
                end = [target["x"] + target["width"] / 2, target["y"] if side == "top" else target["y"] + target["height"]]
                points = _clean([start, [start[0], channel], [end[0], channel], end])
                label = {"x": (start[0] + end[0]) / 2, "y": channel - 14 if side == "top" else channel + 14, "anchor": "middle"}
            else:
                channel = margin / 2 + offset if side == "left" else width - margin / 2 - offset
                start = [source["x"] if side == "left" else source["x"] + source["width"], source["y"] + source["height"] / 2]
                end = [target["x"] if side == "left" else target["x"] + target["width"], target["y"] + target["height"] / 2]
                points = _clean([start, [channel, start[1]], [channel, end[1]], end])
                label_width = 8 * len(edge.get("label", "")) + 16
                label = {"x": channel + label_width / 2 + 10 if side == "left" else channel - label_width / 2 - 10,
                         "y": (start[1] + end[1]) / 2, "anchor": "middle"}
            candidates.append(("channel_" + side, points, label))
    return candidates


def _place_label(edge, route, placed_labels, routes, nodes, width, height):
    if not edge.get("label"):
        return None, None, None
    primary = route["label_position"]
    alternatives = [primary,
                    {**primary, "y": primary["y"] - 28}, {**primary, "y": primary["y"] + 28},
                    {**primary, "y": primary["y"] - 70}, {**primary, "y": primary["y"] + 70},
                    {**primary, "y": primary["y"] - 120}, {**primary, "y": primary["y"] + 120},
                    {**primary, "x": primary["x"] - 36}, {**primary, "x": primary["x"] + 36}]
    node_boxes = [[n["x"], n["y"], n["x"] + n["width"], n["y"] + n["height"]] for n in nodes]
    all_routes = routes + [(route["id"], route["points"])]
    for position in alternatives:
        box = label_box(position, edge["label"])
        in_bounds = box[0] >= 0 and box[1] >= 0 and box[2] <= width and box[3] <= height
        overlaps = any(_overlap(box, other) for other in node_boxes + [item[1] for item in placed_labels])
        connector_hit = any(_segment_intersects_rect(a, b, box) for _, points in all_routes for a, b in zip(points, points[1:]))
        if in_bounds and not overlaps and not connector_hit:
            return position, box, None
    return primary, label_box(primary, edge["label"]), f"edge {edge['id']}: label requires visual overlap review"


def build_layout(manifest, layout_input, rank, error_type=ValueError):
    orientation = layout_input["orientation"]
    nodes, edges = manifest["nodes"], manifest["edges"]
    groups = {}
    for node in nodes:
        groups.setdefault(rank[node["id"]], []).append(node)
    max_group = max(len(group) for group in groups.values())
    box_w = max(160, min(420, max(14 * len(node["label"]) + 48 for node in nodes)))
    box_h, gap_x, gap_y = 76, 110, 90
    canvas = layout_input.get("canvas", {})
    fixed = bool(canvas.get("width") or canvas.get("height"))
    margin = 70 if fixed else max(70, 70 + 16 * max(0, len(edges) - 4))
    if orientation in {"LR", "RL"}:
        width = int(canvas.get("width", 2 * margin + len(groups) * box_w + (len(groups) - 1) * gap_x))
        height = int(canvas.get("height", 2 * margin + max_group * box_h + (max_group - 1) * gap_y))
    else:
        width = int(canvas.get("width", 2 * margin + max_group * box_w + (max_group - 1) * gap_x))
        height = int(canvas.get("height", 2 * margin + len(groups) * box_h + (len(groups) - 1) * gap_y))
    if width <= 0 or height <= 0 or width > 6000 or height > 6000:
        raise error_type(f"invalid or excessive canvas size {width}x{height}")
    positions = {}
    for level in sorted(groups):
        for row, node in enumerate(groups[level]):
            if orientation == "LR":
                x, y = margin + level * (box_w + gap_x), margin + row * (box_h + gap_y)
            elif orientation == "RL":
                x, y = width - margin - box_w - level * (box_w + gap_x), margin + row * (box_h + gap_y)
            elif orientation == "TB":
                x, y = margin + row * (box_w + gap_x), margin + level * (box_h + gap_y)
            else:
                x, y = margin + row * (box_w + gap_x), height - margin - box_h - level * (box_h + gap_y)
            positions[node["id"]] = {"x": x, "y": y, "width": box_w, "height": box_h}
    layout_nodes = [{"id": n["id"], "label": n["label"], **positions[n["id"]]} for n in nodes]
    if any(n["x"] < 0 or n["y"] < 0 or n["x"] + box_w > width or n["y"] + box_h > height for n in layout_nodes):
        raise error_type("fixed canvas cannot contain the required nodes; content was not cropped or moved outside the canvas")
    counts, seen = {}, {}
    for edge in edges:
        pair = (edge["source"], edge["target"])
        counts[pair] = counts.get(pair, 0) + 1
    output_edges, placed_labels, routes = [], [], []
    for edge in edges:
        source, target = positions[edge["source"]], positions[edge["target"]]
        pair = (edge["source"], edge["target"])
        lane = seen.get(pair, 0)
        seen[pair] = lane + 1
        lane -= (counts[pair] - 1) / 2
        delta = rank[edge["target"]] - rank[edge["source"]]
        if edge["source"] == edge["target"]:
            candidates = _self_loop_candidates(source, lane)
        else:
            direct = _direct_candidate(edge, source, target, orientation, delta) if counts[pair] == 1 else None
            candidates = ([direct] if direct else []) + _channel_candidates(edge, source, target, orientation, delta, lane, len(edges), width, height, margin)
        selected, rejected = None, []
        for kind, points, label_position in candidates:
            problems = route_errors(points, layout_nodes, width, height)
            duplicate = next((old_id for old_id, old_points in routes if old_points == points), None)
            if duplicate:
                problems.append("route duplicates edge " + duplicate)
            if not problems:
                selected = {"id": edge["id"], "route_kind": kind, "points": points, "label_position": label_position}
                break
            rejected.extend(problems)
        if selected is None:
            raise error_type(f"no canvas-bounded, node-avoiding route for edge {edge['id']}: " + "; ".join(sorted(set(rejected))[:4]))
        label_position, bbox, label_warning = _place_label(edge, selected, placed_labels, routes, layout_nodes, width, height)
        route = {**edge, "route_kind": selected["route_kind"], "points": selected["points"],
                 "label_position": label_position, "label_bbox": bbox}
        _attach_ports(route, {node["id"]: node for node in layout_nodes})
        if label_warning:
            route["warnings"] = [label_warning]
        output_edges.append(route)
        routes.append((edge["id"], route["points"]))
        if bbox:
            placed_labels.append((edge["id"], bbox))
    layout = {"case_id": manifest["case_id"], "orientation": orientation,
              "canvas": {"width": width, "height": height}, "box": {"width": box_w, "height": box_h},
              "nodes": layout_nodes, "edges": output_edges, "output_file": layout_input["output_file"],
              "source_image": layout_input.get("source_image"), "allowed_changes": layout_input.get("allowed_changes", [])}
    errors, warnings = review_layout(layout)
    if errors:
        raise error_type("layout geometry validation failed: " + "; ".join(errors))
    layout["warnings"] = warnings
    return layout
