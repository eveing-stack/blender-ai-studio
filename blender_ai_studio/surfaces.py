# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Build only the current rows, faces or spline points in a managed scene."""
import math

import bpy
from mathutils import Vector

from . import scene


def interpolate(rows, subdivisions):
    """Cubic Hermite interpolation with flat end tangents and no overshoot."""
    if subdivisions == 1:
        return rows

    def tangent(before, after):
        return 2 * before * after / (before + after) if before * after > 0 else 0

    result = []
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        result.append(a)
        prev = rows[i-1] if i else a
        after = rows[i+2] if i+2 < len(rows) else b
        for j in range(1, subdivisions):
            t = j / subdivisions
            u = t*t*(3-2*t)
            result.append([x + (y-x)*u + t*(1-t)*(
                (1-t)*tangent(x-p, y-x) - t*tangent(y-x, q-y))
                for p, x, y, q in zip(prev, a, b, after)])
    return result + rows[-1:]


def sections(op):
    sub = op.get("subdivisions", 1)
    if op["op"] == "grid":
        rows = op["rows"]
        if sub == 1:
            return rows
        flat = interpolate([[v for p in row for v in p] for row in rows], sub)
        return [[row[k:k+3] for k in range(0, len(row), 3)] for row in flat]
    count = op.get("segments", 96)
    angles = [math.tau * i / count for i in range(count)]
    ring = [(math.cos(a), math.sin(a)) for a in angles]
    profiles = op.get("sections")
    if op["op"] == "lathe":
        profiles = [[0, 0, z, radius, radius] for z, radius in op["profile"]]
    return [[(x+rx*u, y+ry*v, z) for u, v in ring]
            for x, y, z, rx, ry in interpolate(profiles, sub)]


def geometry(mesh, verts, faces, op, final, caps=False):
    mesh.clear_geometry()
    mesh.from_pydata(verts, [], faces)
    if op.get("smooth", True):
        mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
        if caps:
            mesh.polygons[-1].use_smooth = mesh.polygons[-2].use_smooth = False
    if final and "uv" in op:
        layer = mesh.uv_layers.new(do_init=False)
        coords = op["uv"]
        layer.data.foreach_set("uv", [a for loop in mesh.loops for a in coords[loop.vertex_index]])
    mesh.update()


def surface(obj, op):
    rows = sections(op)
    width, count = len(rows[0]), len(rows)-1
    cyclic = op.get("cyclic", op["op"] != "grid")
    caps = op.get("cap", op["op"] != "grid")
    edges = width if cyclic else width-1
    reverse = op.get("flip", False)
    sides = []
    for i in range(count):
        for j in range(edges):
            a, b = i*width+j, i*width+(j+1) % width
            sides.append((a, a+width, b+width, b) if reverse else (a, b, b+width, a+width))
    flat = [p for row in rows for p in row]

    def sample(t):
        end = t * count
        n = max(0, math.ceil(end)-1)
        k = end - n
        tip = rows[-1] if t == 1 else [
            tuple(x+(y-x)*k for x, y in zip(a, b)) for a, b in zip(rows[n], rows[n+1])]
        faces = sides[:(n+1)*edges]
        if caps and t == 1:
            bottom = tuple(reversed(range(width)))
            top = tuple(range(count*width, (count+1)*width))
            faces += [bottom[::-1], top[::-1]] if reverse else [bottom, top]
        geometry(obj.data, flat[:(n+1)*width] + tip, faces, op, t == 1, caps and t == 1)
        if not bpy.app.background:
            scene.outline(obj, [Vector(p) for p in tip] if t < 1 else None, cyclic)
    return sample


def mesh_build(obj, op):
    vertices, faces = op["vertices"], op["faces"]

    def sample(t):
        if t == 1:
            geometry(obj.data, vertices, faces, op, True)
            return
        remap, current = {}, []
        for face in faces[:max(1, int(t * len(faces)))]:
            current.append([remap.setdefault(i, len(remap)) for i in face])
        geometry(obj.data, [vertices[i] for i in remap], current, op, False)
    return sample


def tube(obj, op):
    path, curve = op["path"], obj.data
    cyclic, bezier = op.get("cyclic", False), op.get("bezier", False)
    curve.dimensions = "3D"
    curve.resolution_u = 10
    curve.bevel_resolution = op.get("resolution", 3)
    curve.bevel_depth = op["radius"]
    curve.use_fill_caps = True
    spline = curve.splines.new("BEZIER" if bezier else "POLY")
    points = spline.bezier_points if bezier else spline.points

    def sample(t):
        end = t * (len(path) - int(not cyclic))
        i = max(0, math.ceil(end)-1)
        coords = path if t == 1 else path[:i+1]
        if t < 1:
            coords.append(Vector(path[i]).lerp(Vector(path[(i+1) % len(path)]), end-i))
        if len(coords) > len(points):
            points.add(len(coords)-len(points))
        # A cyclic path has a moving closing segment until the final sample.
        if len(points) > len(coords):
            curve.splines.clear()
            final = curve.splines.new("BEZIER" if bezier else "POLY")
            current = final.bezier_points if bezier else final.points
            current.add(len(coords)-1)
        else:
            final, current = spline, points
        for point, xyz in zip(current, coords):
            if bezier:
                point.co = xyz
                point.handle_left_type = point.handle_right_type = "AUTO"
            else:
                point.co = (*xyz, 1)
        final.use_cyclic_u = cyclic and t == 1
    return sample


def build(obj, op):
    if op["op"] == "tube":
        return tube(obj, op)
    if op["op"] == "mesh":
        return mesh_build(obj, op)
    return surface(obj, op)
