import base64
import io
from urllib.parse import urlencode

import qrcode
from flask import Blueprint, request, send_file, jsonify

from ..database import get_connection, rows_to_dicts

spaces_bp = Blueprint("spaces", __name__)


def _generate_qr_image(data):
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=2,
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


def _build_scan_url(space_code, request_host=None):
    if request_host:
        return f"{request_host}#/space/{space_code}"
    return f"#/space/{space_code}"


@spaces_bp.get("/", strict_slashes=False)
def list_spaces():
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM spaces ORDER BY area, code").fetchall()
        stats = conn.execute(
            """
            SELECT status, COUNT(*) AS count
            FROM spaces
            GROUP BY status
            """
        ).fetchall()
    return {"items": rows_to_dicts(rows), "stats": {row["status"]: row["count"] for row in stats}}


@spaces_bp.patch("/<int:space_id>")
def update_space(space_id):
    data = request.get_json() or {}
    status = data.get("status")
    plate_number = data.get("plate_number")
    allowed = {"free", "occupied", "reserved", "maintenance"}

    if status not in allowed:
        return {"message": "车位状态不合法"}, 400

    with get_connection() as conn:
        conn.execute(
            """
            UPDATE spaces
            SET status = ?, plate_number = ?, updated_at = datetime('now', 'localtime')
            WHERE id = ?
            """,
            (status, plate_number if status == "occupied" else None, space_id),
        )
        row = conn.execute("SELECT * FROM spaces WHERE id = ?", (space_id,)).fetchone()

    if not row:
        return {"message": "车位不存在"}, 404
    return dict(row)


@spaces_bp.get("/code/<space_code>")
def get_space_by_code(space_code):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM spaces WHERE code = ?", (space_code,)).fetchone()
    if not row:
        return {"message": "车位不存在"}, 404
    return dict(row)


@spaces_bp.get("/<int:space_id>/qrcode")
def get_space_qrcode(space_id):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM spaces WHERE id = ?", (space_id,)).fetchone()
    if not row:
        return {"message": "车位不存在"}, 404

    scan_url = _build_scan_url(row["code"], request.host_url)
    buf = _generate_qr_image(scan_url)
    return send_file(buf, mimetype="image/png", download_name=f"qr_{row['code']}.png")


@spaces_bp.get("/<int:space_id>/qrcode-base64")
def get_space_qrcode_base64(space_id):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM spaces WHERE id = ?", (space_id,)).fetchone()
    if not row:
        return {"message": "车位不存在"}, 404

    scan_url = _build_scan_url(row["code"], request.host_url)
    buf = _generate_qr_image(scan_url)
    img_b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return {"code": row["code"], "image_base64": f"data:image/png;base64,{img_b64}", "scan_url": scan_url}


@spaces_bp.get("/qrcodes-batch")
def get_qrcodes_batch():
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM spaces ORDER BY area, code").fetchall()

    results = []
    for row in rows:
        scan_url = _build_scan_url(row["code"], request.host_url)
        buf = _generate_qr_image(scan_url)
        img_b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        results.append({
            "id": row["id"],
            "code": row["code"],
            "area": row["area"],
            "status": row["status"],
            "image_base64": f"data:image/png;base64,{img_b64}",
            "scan_url": scan_url,
        })
    return {"items": results}
