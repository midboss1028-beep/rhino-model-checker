# -*- coding: utf-8 -*-
import rhinoscriptsyntax as rs
import scriptcontext as sc
import System.Drawing

ROOT_LAYER_NAME = u"问题模型"
ROOT_COLOR = System.Drawing.Color.Red
SUB_COLOR = System.Drawing.Color.LightCoral

# 为了更稳，默认先不检查 IsValid
CHECK_ISVALID = False


def get_target_ids():
    ids = rs.GetObjects(
        "Select Breps / Polysurfaces to check",
        rs.filter.surface | rs.filter.polysurface,
        preselect=True
    )
    return ids if ids else []


def ensure_layer(layer_name, color=None):
    try:
        if not rs.IsLayer(layer_name):
            rs.AddLayer(layer_name, color)
        elif color is not None:
            rs.LayerColor(layer_name, color)
    except Exception as e:
        print("Failed to ensure layer '{}': {}".format(layer_name, e))
    return layer_name


def ensure_root_layer():
    ensure_layer(ROOT_LAYER_NAME, ROOT_COLOR)
    return ROOT_LAYER_NAME


def sanitize_layer_part(name):
    if not name:
        return u"未命名图层"

    cleaned = name.replace("/", "_").replace("\\", "_")
    cleaned = cleaned.strip()
    if not cleaned:
        cleaned = u"未命名图层"
    return cleaned


def is_under_problem_root(layer_name):
    if not layer_name:
        return False
    return layer_name == ROOT_LAYER_NAME or layer_name.startswith(ROOT_LAYER_NAME + u"::")


def get_original_layer_from_problem_layer(layer_name):
    if not layer_name:
        return None

    if layer_name == ROOT_LAYER_NAME:
        return None

    prefix = ROOT_LAYER_NAME + u"::"
    if layer_name.startswith(prefix):
        original = layer_name[len(prefix):]
        return original if original else None

    return None


def get_problem_sub_layer_name(original_layer):
    """
    规则：
    1. 如果对象已经在“问题模型”下，保持当前层不变，不再重复嵌套
    2. 否则映射到 问题模型::原图层
    """
    if not original_layer:
        return ROOT_LAYER_NAME + u"::未命名图层"

    if original_layer == ROOT_LAYER_NAME:
        return ROOT_LAYER_NAME + u"::未命名图层"

    if original_layer.startswith(ROOT_LAYER_NAME + u"::"):
        return original_layer

    parts = original_layer.split("::")
    safe_parts = [sanitize_layer_part(p) for p in parts]
    return ROOT_LAYER_NAME + u"::" + u"::".join(safe_parts)


def ensure_problem_sub_layer(target_layer):
    parts = target_layer.split("::")
    current = parts[0]
    ensure_layer(current, ROOT_COLOR)

    for part in parts[1:]:
        current = current + u"::" + part
        if current == ROOT_LAYER_NAME:
            ensure_layer(current, ROOT_COLOR)
        else:
            ensure_layer(current, SUB_COLOR)

    return target_layer


def ensure_normal_layer(layer_name):
    if not layer_name:
        return None

    parts = layer_name.split("::")
    current = parts[0]
    ensure_layer(current)

    for part in parts[1:]:
        current = current + u"::" + part
        ensure_layer(current)

    return layer_name


def check_problem_flags(obj_id):
    try:
        brep = rs.coercebrep(obj_id)
        if not brep:
            return None

        reasons = []

        try:
            if not brep.IsManifold:
                reasons.append("Non-manifold")
        except Exception as e:
            print("IsManifold failed for {}: {}".format(obj_id, e))

        try:
            if not brep.IsSolid:
                reasons.append("Open / Not solid")
        except Exception as e:
            print("IsSolid failed for {}: {}".format(obj_id, e))

        if CHECK_ISVALID:
            try:
                if not brep.IsValid:
                    reasons.append("Invalid")
            except Exception as e:
                print("IsValid failed for {}: {}".format(obj_id, e))

        source_layer = None
        try:
            source_layer = rs.ObjectLayer(obj_id) or u"未命名图层"
        except Exception as e:
            print("ObjectLayer failed for {}: {}".format(obj_id, e))
            source_layer = u"未命名图层"

        return {
            "is_problem": len(reasons) > 0,
            "source_layer": source_layer,
            "reasons": reasons
        }

    except Exception as e:
        print("Skipped object {} because of error: {}".format(obj_id, e))
        return None


def collect_actions(obj_ids):
    to_problem = []
    to_original = []

    total = len(obj_ids)
    rs.StatusBarProgressMeterShow("Checking Breps", 0, total, True, True)

    try:
        for i, obj_id in enumerate(obj_ids):
            rs.StatusBarProgressMeterUpdate(i)

            info = check_problem_flags(obj_id)
            if not info:
                continue

            source_layer = info["source_layer"]
            is_problem = info["is_problem"]

            if is_under_problem_root(source_layer):
                if not is_problem:
                    original_layer = get_original_layer_from_problem_layer(source_layer)
                    if original_layer:
                        to_original.append({
                            "id": obj_id,
                            "source_layer": source_layer,
                            "target_layer": original_layer,
                            "reasons": info["reasons"]
                        })
            else:
                if is_problem:
                    target_layer = get_problem_sub_layer_name(source_layer)
                    to_problem.append({
                        "id": obj_id,
                        "source_layer": source_layer,
                        "target_layer": target_layer,
                        "reasons": info["reasons"]
                    })
    finally:
        rs.StatusBarProgressMeterHide()

    return to_problem, to_original


def ensure_target_layers_for_problem(items):
    ensure_root_layer()

    target_layers = sorted(set([item["target_layer"] for item in items]))
    total = len(target_layers)
    if total == 0:
        return

    rs.StatusBarProgressMeterShow("Creating Problem Layers", 0, total, True, True)

    try:
        for i, layer_name in enumerate(target_layers):
            rs.StatusBarProgressMeterUpdate(i)
            try:
                ensure_problem_sub_layer(layer_name)
            except Exception as e:
                print("Failed to create problem layer '{}': {}".format(layer_name, e))
    finally:
        rs.StatusBarProgressMeterHide()


def ensure_target_layers_for_restore(items):
    target_layers = sorted(set([item["target_layer"] for item in items]))
    total = len(target_layers)
    if total == 0:
        return

    rs.StatusBarProgressMeterShow("Ensuring Original Layers", 0, total, True, True)

    try:
        for i, layer_name in enumerate(target_layers):
            rs.StatusBarProgressMeterUpdate(i)
            try:
                ensure_normal_layer(layer_name)
            except Exception as e:
                print("Failed to ensure original layer '{}': {}".format(layer_name, e))
    finally:
        rs.StatusBarProgressMeterHide()


def move_objects(items, title):
    moved_ids = []
    total = len(items)

    if total == 0:
        return moved_ids

    rs.StatusBarProgressMeterShow(title, 0, total, True, True)

    try:
        for i, item in enumerate(items):
            rs.StatusBarProgressMeterUpdate(i)

            obj_id = item["id"]
            target_layer = item["target_layer"]

            try:
                if rs.IsObject(obj_id) and rs.IsLayer(target_layer):
                    rs.ObjectLayer(obj_id, target_layer)
                    moved_ids.append(obj_id)
            except Exception as e:
                print("Failed to move object {} to '{}': {}".format(obj_id, target_layer, e))
    finally:
        rs.StatusBarProgressMeterHide()

    return moved_ids


def safe_select_objects(obj_ids):
    if not obj_ids:
        return

    try:
        rs.UnselectAllObjects()
    except Exception as e:
        print("UnselectAllObjects failed: {}".format(e))

    valid_ids = []
    for obj_id in obj_ids:
        try:
            if rs.IsObject(obj_id):
                valid_ids.append(obj_id)
        except:
            pass

    if not valid_ids:
        return

    try:
        rs.SelectObjects(valid_ids)
    except Exception as e:
        print("SelectObjects failed: {}".format(e))

    try:
        sc.doc.Views.Redraw()
    except Exception as e:
        print("Redraw failed: {}".format(e))


def get_all_problem_layers():
    try:
        all_layers = rs.LayerNames()
        if not all_layers:
            return []
        result = []
        for layer in all_layers:
            if layer == ROOT_LAYER_NAME or layer.startswith(ROOT_LAYER_NAME + u"::"):
                result.append(layer)
        return result
    except Exception as e:
        print("Failed to get layer names: {}".format(e))
        return []


def get_safe_current_layer():
    """
    找一个安全图层作为当前图层，避免删除问题图层时删到当前图层。
    优先选择非问题图层；如果没有，就创建/使用 Default。
    """
    current = None
    try:
        current = rs.CurrentLayer()
    except:
        pass

    if current and not is_under_problem_root(current):
        return current

    try:
        all_layers = rs.LayerNames() or []
    except:
        all_layers = []

    for layer in all_layers:
        if not is_under_problem_root(layer):
            return layer

    fallback_names = [u"Default", u"0", u"默认"]
    for name in fallback_names:
        try:
            if not rs.IsLayer(name):
                rs.AddLayer(name)
            return name
        except:
            pass

    try:
        rs.AddLayer(u"SafeLayer")
        return u"SafeLayer"
    except:
        return None


def ensure_safe_current_layer_before_cleanup():
    """
    如果当前图层在问题模型下，先切走。
    """
    try:
        current = rs.CurrentLayer()
    except Exception as e:
        print("Failed to read current layer: {}".format(e))
        return

    if is_under_problem_root(current):
        safe_layer = get_safe_current_layer()
        if safe_layer and rs.IsLayer(safe_layer) and safe_layer != current:
            try:
                rs.CurrentLayer(safe_layer)
                print("Switched current layer from '{}' to '{}' before cleanup.".format(current, safe_layer))
            except Exception as e:
                print("Failed to switch current layer to '{}': {}".format(safe_layer, e))


def delete_empty_problem_layers():
    """
    删除所有空的“问题模型”子图层；
    如果根图层最后也空了，则一并删除。
    关键修复：
    - 删除前先确保当前图层不在问题图层下
    - 永远不删除当前图层
    """
    deleted = []

    ensure_safe_current_layer_before_cleanup()

    try:
        current_layer = rs.CurrentLayer()
    except:
        current_layer = None

    all_problem_layers = get_all_problem_layers()
    if not all_problem_layers:
        return deleted

    all_problem_layers.sort(key=lambda x: x.count("::"), reverse=True)

    for layer in all_problem_layers:
        try:
            if current_layer and layer == current_layer:
                print("Skip deleting current layer '{}'.".format(layer))
                continue

            objs = rs.ObjectsByLayer(layer)
            has_objs = bool(objs and len(objs) > 0)

            children = rs.LayerChildren(layer)
            has_children = bool(children and len(children) > 0)

            if (not has_objs) and (not has_children):
                if rs.IsLayer(layer):
                    rs.DeleteLayer(layer)
                    deleted.append(layer)
        except Exception as e:
            print("Failed to delete layer '{}': {}".format(layer, e))

    try:
        current_layer = rs.CurrentLayer()
    except:
        current_layer = None

    try:
        if rs.IsLayer(ROOT_LAYER_NAME):
            if current_layer == ROOT_LAYER_NAME:
                print("Skip deleting current root layer '{}' because it is current.".format(ROOT_LAYER_NAME))
            else:
                objs = rs.ObjectsByLayer(ROOT_LAYER_NAME)
                has_objs = bool(objs and len(objs) > 0)

                children = rs.LayerChildren(ROOT_LAYER_NAME)
                has_children = bool(children and len(children) > 0)

                if (not has_objs) and (not has_children):
                    rs.DeleteLayer(ROOT_LAYER_NAME)
                    deleted.append(ROOT_LAYER_NAME)
    except Exception as e:
        print("Failed to delete root layer '{}': {}".format(ROOT_LAYER_NAME, e))

    return deleted


def show_no_problem_message():
    try:
        rs.MessageBox(u"本次检测结果良好，未发现问题模型。", 0, u"模型体检结果")
    except Exception as e:
        print("MessageBox failed: {}".format(e))
        print("本次检测结果良好，未发现问题模型。")


def show_summary(moved_to_problem_count, restored_count, deleted_layer_count):
    msg = u"本次处理完成：\n\n"
    msg += u"→ 移入“问题模型”的构件：{}\n".format(moved_to_problem_count)
    msg += u"→ 已修复并移回原图层的构件：{}\n".format(restored_count)
    msg += u"→ 自动删除的空问题图层：{}\n".format(deleted_layer_count)
    msg += u"\n当前几何有效性检查 IsValid：{}".format(CHECK_ISVALID)
    rs.MessageBox(msg, 0, u"模型体检结果")


def main():
    target_ids = get_target_ids()
    if not target_ids:
        return

    to_problem, to_original = collect_actions(target_ids)

    if not to_problem and not to_original:
        show_no_problem_message()
        return

    ensure_target_layers_for_problem(to_problem)
    ensure_target_layers_for_restore(to_original)

    moved_to_problem = move_objects(to_problem, "Moving Problem Objects")
    restored_to_original = move_objects(to_original, "Restoring Fixed Objects")

    deleted_layers = delete_empty_problem_layers()

    changed_ids = moved_to_problem + restored_to_original
    safe_select_objects(changed_ids)

    print("Moved to problem layer: {}".format(len(moved_to_problem)))
    print("Restored to original layer: {}".format(len(restored_to_original)))
    print("Deleted empty problem layers: {}".format(len(deleted_layers)))
    print("CHECK_ISVALID = {}".format(CHECK_ISVALID))

    show_summary(len(moved_to_problem), len(restored_to_original), len(deleted_layers))


if __name__ == "__main__":
    main()