"""
routes/teacher.py — Teacher Blueprint
"""
import logging
from datetime import datetime, timedelta
from flask import (Blueprint, render_template, redirect, url_for,
                   request, session, flash, jsonify, g, make_response, render_template_string)
from .. import db
from ..models import User, Receipt, Attendance, StudentFee, Schedule, ScheduleJoin, ScheduleInvite, BonusAccess
from ..services.attendance import (
    add_attendance,
    cancel_receipt,
    delete_attendance,
    generate_receipts,
    get_student_progress,
    mark_receipt_paid,
    set_custom_fee,
)
from ..services.i18n import tr, fmt_date, random_quote, to_wib, fmt_idr
from ..services.security import hash_password

logger = logging.getLogger(__name__)
teacher_bp = Blueprint("teacher", __name__)

def _is_ajax():
    return request.headers.get('X-Requested-With') == 'XMLHttpRequest'

def teacher_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        user = db.session.get(User, session["user_id"])
        if not user or user.role != "teacher":
            return redirect(url_for("student.dashboard"))
        return f(*args, **kwargs)
    return decorated

def _get_teacher():
    return db.session.get(User, session.get("user_id"))

@teacher_bp.route("/teacher/dashboard")
@teacher_required
def dashboard():
    teacher = _get_teacher()
    from ..services.prepaid import visible_students
    all_students = visible_students(teacher.id).all()
    
    # 🔥 AUTO-GENERATE RECEIPT TRIGGER 🔥
    for s in all_students:
        generate_receipts(s.id, teacher.id)

    receipts = Receipt.query.filter_by(teacher_id=teacher.id).order_by(Receipt.issue_date.desc()).all()
    progress = get_student_progress(teacher.id)
    
    custom_fees = {sf.student_id: sf.fee_idr for sf in StudentFee.query.filter_by(teacher_id=teacher.id).all()}
    custom_fee_types = {sf.student_id: sf.packet_type for sf in StudentFee.query.filter_by(teacher_id=teacher.id).all()}
    pay_first_ids = {sf.student_id for sf in StudentFee.query.filter_by(teacher_id=teacher.id).all() if sf.pay_first}
    fee_row_ids = set(custom_fee_types)
    invoice_due_ids = {r.student_id for r in receipts if r.kind == "prepaid" and not r.paid}
    
    unbilled_records = Attendance.query.filter_by(teacher_id=teacher.id, billed=False).order_by(Attendance.date.desc()).all()
    unpaid_cnt = sum(1 for r in receipts if not r.paid)
    
    schedules = Schedule.query.filter_by(teacher_id=teacher.id).order_by(Schedule.scheduled_at.desc()).all()
    up_count = sum(1 for s in schedules if not s.cancelled)

    student_sessions = {s.id: Attendance.query.filter_by(student_id=s.id, teacher_id=teacher.id).count() for s in all_students}
    student_unbilled = {s.id: Attendance.query.filter_by(student_id=s.id, teacher_id=teacher.id, billed=False).count() for s in all_students}

    # --- VIP Notification Radar 📡 ---
    import json as _json
    try:
        seen = _json.loads(teacher.seen_pips or "{}")
    except Exception:
        seen = {}

    if not seen:
        seen = {
            "classes": up_count,
            "attendance": len(unbilled_records),
            "receipts": unpaid_cnt,
        }
        try:
            teacher.seen_pips = _json.dumps(seen)
            db.session.commit()
        except Exception:
            pass

    def _pip(tab, current):
        last = seen.get(tab, None)
        if last is None:
            return False
        return current > int(last)

    show_classes_pip    = up_count > 0 and _pip("classes", up_count)
    show_attendance_pip = len(unbilled_records) > 0 and _pip("attendance", len(unbilled_records))
    show_receipts_pip   = unpaid_cnt > 0 and _pip("receipts", unpaid_cnt)
    # ----------------------------------------------------

    from ..services.streaks import TIERS, compute_streaks
    streaks = compute_streaks([s.id for s in all_students])
    streak_tiers = [{"min": t[0], "key": t[1], "char": t[2], "name": t[3], "zh": t[4]} for t in TIERS]

    from ..models import HskActivity, HskGame, HskKnown
    from .hsk import LEVELS as _HSK_LEVELS, _entries as _hsk_entries
    sids = [s.id for s in all_students] or [0]
    hsk_stats = {}                    # {student_id: {level: {known, total, reviews, last}}}
    for lv in _HSK_LEVELS:
        total_words = len(_hsk_entries(lv))
        counts = dict(db.session.query(HskKnown.user_id, db.func.count(HskKnown.id))
                      .filter(HskKnown.level == lv, HskKnown.user_id.in_(sids)).group_by(HskKnown.user_id).all())
        for a_ in HskActivity.query.filter(HskActivity.level == lv, HskActivity.user_id.in_(sids)).all():
            hsk_stats.setdefault(a_.user_id, {})[lv] = {"known": counts.get(a_.user_id, 0), "total": total_words,
                "reviews": a_.reviews or 0, "last": a_.last_at.strftime("%d %b %Y") if a_.last_at else ""}
        for uid_, c_ in counts.items():
            hsk_stats.setdefault(uid_, {}).setdefault(lv, {"known": c_, "total": total_words, "reviews": 0, "last": ""})

    for g_ in HskGame.query.filter(HskGame.user_id.in_(sids)).all():
        e_ = hsk_stats.setdefault(g_.user_id, {}).setdefault(g_.level, {"known": 0, "total": len(_hsk_entries(g_.level)), "reviews": 0, "last": ""})
        e_.setdefault("games", {})[g_.game] = {"best": g_.best, "plays": g_.plays}

    bonus_grants = {}
    for g_ in BonusAccess.query.filter(BonusAccess.student_id.in_([s.id for s in all_students] or [0])).all():
        bonus_grants.setdefault(g_.student_id, set()).add(g_.level)

    from ..services.prepaid import inactive_ids
    return render_template("teacher/dashboard.html", inactive_ids=inactive_ids(teacher.id),
        user=teacher, receipts=receipts, all_students=all_students, bonus_grants=bonus_grants,
        streaks=streaks, streak_tiers=streak_tiers, hsk_stats=hsk_stats,
        progress=progress, custom_fees=custom_fees, custom_fee_types=custom_fee_types,
        pay_first_ids=pay_first_ids, fee_row_ids=fee_row_ids, invoice_due_ids=invoice_due_ids,
        unbilled_records=unbilled_records, unpaid_cnt=unpaid_cnt, 
        schedules=schedules, up_count=up_count, attn_count=len(unbilled_records),
        student_sessions=student_sessions, student_unbilled=student_unbilled,
        student_count=len(all_students), now=(datetime.utcnow() + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M"),
        show_classes_pip=show_classes_pip, 
        show_attendance_pip=show_attendance_pip, 
        show_receipts_pip=show_receipts_pip,
        quote=random_quote())

@teacher_bp.route("/teacher/delete_student/<int:student_id>", methods=["POST"])
@teacher_required
def delete_student(student_id):
    """Delete a student account and all of their data (attendance, receipts, streaks, quiz results).
    Only students this teacher can see; teachers can never be deleted here."""
    from ..services.accounts import erase_student
    from ..services.prepaid import visible_students
    student = visible_students(_get_teacher().id).filter(User.id == student_id).first()
    if not student:
        return jsonify(ok=False, msg="Student not found"), 404
    name = student.name()
    try:
        erase_student(student)
        db.session.commit()
    except Exception:
        db.session.rollback()
        logger.exception("Could not delete student %s", student_id)
        return jsonify(ok=False, msg="Could not delete. Nothing was changed."), 500
    return jsonify(ok=True, msg=f"{name} was deleted.")


@teacher_bp.route("/teacher/bonus_access", methods=["POST"])
@teacher_required
def bonus_access():
    """Unlock / lock one Bonus Course level for one student, or for all of the teacher's students.
    Body (JSON): {"student_id": 12 | "all", "level": 1|2|3, "on": true|false}"""
    from ..services.prepaid import visible_students
    data = request.get_json(silent=True) or {}
    try:
        level = int(data.get("level"))
    except (TypeError, ValueError):
        level = 0
    if level not in (1, 2, 3, 4):
        return jsonify(ok=False, msg="Unknown level"), 400
    on = bool(data.get("on"))
    mine = {s.id for s in visible_students(_get_teacher().id).all()}
    if data.get("student_id") == "all":
        targets = mine
    else:
        try:
            sid = int(data.get("student_id"))
        except (TypeError, ValueError):
            return jsonify(ok=False, msg="Unknown student"), 400
        if sid not in mine:
            return jsonify(ok=False, msg="Unknown student"), 404
        targets = {sid}
    have = {a.student_id: a for a in BonusAccess.query.filter(
        BonusAccess.level == level, BonusAccess.student_id.in_(targets or [0])).all()}
    for sid in targets:
        if on and sid not in have:
            db.session.add(BonusAccess(student_id=sid, level=level))
            from ..services.notify import notify
            notify([sid], "hsk", f"HSK {level} is open for you", "Open Bonus Courses to start.", f"/hsk{level}")
        elif not on and sid in have:
            db.session.delete(have[sid])
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify(ok=False, msg="Could not save. Please try again."), 500
    return jsonify(ok=True, level=level, on=on, count=len(targets))


@teacher_bp.route("/teacher/announce", methods=["POST"])
@teacher_required
def announce():
    """A short message from the teacher to every student's notification bell."""
    from ..services.notify import notify, student_ids
    msg = ((request.get_json(silent=True) or {}).get("message") or "").strip()
    if not msg:
        return jsonify(ok=False, msg="Write a message first."), 400
    ids = student_ids()
    notify(ids, "info", "Message from your teacher", msg[:280])
    db.session.commit()
    return jsonify(ok=True, sent=len(ids))


@teacher_bp.route("/teacher/update_settings", methods=["POST"])
@teacher_required
def update_settings():
    teacher = _get_teacher()
    teacher.bank_account = request.form.get("bank", "").strip()[:100]
    teacher.bank_name = request.form.get("bank_name", "").strip()[:100]
    teacher.fee_idr = int(request.form.get("fee") or 0)
    teacher.email = request.form.get("email", "").strip()[:200]
    dn = request.form.get("display_name", "").strip()[:100]
    if dn: teacher.display_name = dn
    db.session.commit()
    return jsonify(ok=True, msg=tr("ok_saved")) if _is_ajax() else redirect(url_for("teacher.dashboard"))

@teacher_bp.route("/teacher/toggle_active/<int:student_id>", methods=["POST"])
@teacher_required
def toggle_active(student_id):
    from ..models import InactiveStudent
    from ..services.prepaid import visible_students, inactive_ids
    teacher = User.query.get(session["user_id"])
    if visible_students(teacher.id).filter(User.id == student_id).first():
        if student_id in inactive_ids(teacher.id):
            InactiveStudent.query.filter_by(teacher_id=teacher.id, student_id=student_id).delete()
        else:
            db.session.add(InactiveStudent(teacher_id=teacher.id, student_id=student_id))
        db.session.commit()
    return redirect(url_for("teacher.dashboard"))

@teacher_bp.route("/teacher/set_fee", methods=["POST"])
@teacher_required
def set_fee():
    teacher = _get_teacher()
    student_id = request.form.get("student_id", type=int)
    fee_val = request.form.get("fee", type=int)
    packet_type = request.form.get("packet_type", "session")
    if packet_type not in ("session", "monthly"):
        packet_type = "session"
    # the form sends a hidden "0" and, when ticked, a "1" as well
    pay_first = "1" in request.form.getlist("pay_first")
    if student_id and fee_val is not None:
        from ..services.prepaid import visible_students, ensure_upfront_invoice, apply_prepaid_coverage
        if not visible_students(teacher.id).filter(User.id == student_id).first():
            return jsonify(ok=False, msg="Student not found"), 404
        set_custom_fee(teacher.id, student_id, fee_val, packet_type, pay_first=pay_first)
        invoice = None
        if pay_first and fee_val > 0:
            apply_prepaid_coverage(student_id, teacher.id)
            invoice = ensure_upfront_invoice(student_id, teacher.id, force_first=True)
        msg = tr("ok_saved")
        if invoice:
            msg += f" · Invoice Rp {fmt_idr(invoice.total_fee)} issued, to be paid before class."
        return jsonify(ok=True, msg=msg, fee_fmt=fmt_idr(fee_val), pay_first=pay_first,
                       invoice=bool(invoice), reload=bool(invoice))
    return jsonify(ok=False, msg="Invalid input"), 400

@teacher_bp.route("/teacher/add_attendance", methods=["POST"])
@teacher_required
def manual_add_attendance():
    teacher = _get_teacher()
    student_id = request.form.get("student_id", type=int)
    note = request.form.get("note", "").strip()
    date_str = request.form.get("date", "")
    
    dt = datetime.strptime(date_str, "%Y-%m-%dT%H:%M") if date_str else datetime.utcnow()
    
    add_attendance(student_id=student_id, teacher_id=teacher.id, date=dt, note=note, source='teacher')
    progress = get_student_progress(teacher.id)
    
    # ── FIX: Template string langsung dirender tanpa file partial baru & hilangkan /8 ──
    template_str = """
    {% if progress %}
    <div class="data-table">
      <div class="dt-head" style="grid-template-columns:1fr 80px 80px">
        <span>Student</span><span>Unbilled</span><span></span>
      </div>
      {% for sp in progress %}
      {% set is_zero = sp.count == 0 %}
      <div class="dt-row prog-row" id="prog-{{ sp.student_id }}"
           style="grid-template-columns:1fr 80px 80px;cursor:pointer{% if is_zero %};opacity:.65{% endif %}"
           data-id="{{ sp.student_id }}" data-name="{{ sp.name }}">
        <div>
          <div class="dt-name">{{ sp.name }}</div>
          <div class="dt-meta">
            {% if sp.dates %}Last: {{ fmt_date(to_wib(sp.dates[-1])) }}
            {% else %}<span style="color:var(--text3);font-style:italic">No unbilled sessions</span>{% endif %}
          </div>
        </div>
        <div style="font-weight:700;font-size:.92rem;color:{% if is_zero %}var(--text3){% else %}var(--text){% endif %}">
            {{ sp.count }}
        </div>
        <div style="display: flex; gap: 4px; justify-content: flex-end;">
          <form class="force-rc-form" method="POST" action="{{ url_for('teacher.force_receipt', student_id=sp.student_id) }}" style="margin:0;">
            <input type="hidden" name="csrf_token" value="{{ csrf_token() }}"/>
            <button type="submit" class="btn bgh bsm" title="Force Print Receipt" {% if is_zero %}disabled{% endif %}>🧾</button>
          </form>
          <button type="button" class="btn bg bsm view-attn-btn" data-id="{{ sp.student_id }}" data-name="{{ sp.name }}">📋</button>
        </div>
      </div>
      {% endfor %}
    </div>
    {% else %}
      <div class="empty-inline" id="progressEmpty">{{ tr('no_students') }}</div>
    {% endif %}
    """
    
    progress_html = render_template_string(template_str, progress=progress, fmt_date=fmt_date, to_wib=to_wib, tr=tr)
    
    return jsonify(ok=True, msg=tr("ok_attn"), progress_html=progress_html)

@teacher_bp.route("/teacher/delete_attendance/<int:att_id>", methods=["POST"])
@teacher_required
def remove_attendance(att_id):
    teacher = _get_teacher()
    if delete_attendance(att_id, teacher.id):
        return jsonify(ok=True, msg=tr("ok_deleted")) if _is_ajax() else redirect(url_for("teacher.dashboard"))
    return jsonify(ok=False, msg="Not found"), 404

@teacher_bp.route("/teacher/edit_attendance/<int:att_id>", methods=["POST"])
@teacher_required
def edit_attendance(att_id):
    teacher = _get_teacher()
    record = db.session.get(Attendance, att_id)
    if not record or record.teacher_id != teacher.id:
        return jsonify(ok=False, msg="Not found"), 404
    
    date_str = request.form.get("new_date", "")
    try:
        dt_local = datetime.strptime(date_str, "%Y-%m-%dT%H:%M")
        record.date = dt_local - timedelta(hours=7)
        db.session.commit()
        return jsonify(ok=True, msg=tr("ok_saved"), att_id=att_id, new_date_fmt=fmt_date(to_wib(record.date)))
    except ValueError:
        return jsonify(ok=False, msg="Invalid date"), 400

@teacher_bp.route("/teacher/edit_receipt_time/<int:receipt_id>", methods=["POST"])
@teacher_required
def edit_receipt_time(receipt_id):
    receipt = db.session.get(Receipt, receipt_id)
    teacher = _get_teacher()
    if not receipt or receipt.teacher_id != teacher.id:
        return jsonify(ok=False, msg="Not found"), 404
    
    new_issue_date_str = request.form.get("issue_date")
    try:
        new_date = datetime.strptime(new_issue_date_str, "%Y-%m-%dT%H:%M")
        receipt.issue_date = new_date
        db.session.commit()
        return jsonify(ok=True, msg="Time updated", new_date=fmt_date(to_wib(new_date)))
    except ValueError:
        return jsonify(ok=False, msg="Invalid date format"), 400

@teacher_bp.route("/teacher/edit_receipt/<int:receipt_id>", methods=["POST"])
@teacher_required
def edit_receipt(receipt_id):
    receipt = db.session.get(Receipt, receipt_id)
    teacher = _get_teacher()
    
    if not receipt or receipt.teacher_id != teacher.id:
        return jsonify(ok=False, msg="Receipt not found"), 404
    
    try:
        new_fee = request.form.get("total_fee", type=int)
        new_qty = request.form.get("custom_qty", type=int)
        new_type = request.form.get("packet_type")
        
        if new_fee is not None:
            receipt.total_fee = new_fee
        if new_qty is not None:
            receipt.custom_qty = new_qty
        if new_type in ["session", "monthly"]:
            receipt.packet_type = new_type
            
        db.session.commit()
        return jsonify(ok=True, msg="Detail receipt berhasil diperbarui!")
    except Exception as e:
        return jsonify(ok=False, msg=str(e)), 400

@teacher_bp.route("/teacher/reset_student_password/<int:student_id>", methods=["POST"])
@teacher_required
def reset_student_password(student_id):
    from ..services.prepaid import visible_students
    student = visible_students(_get_teacher().id).filter(User.id == student_id).first()
    new_pw = request.form.get("new_password", "").strip()
    if student and len(new_pw) >= 6:
        student.password = hash_password(new_pw)
        db.session.commit()
        return jsonify(ok=True, msg=f"Password reset for {student.name()}")
    return jsonify(ok=False, msg="Invalid password"), 400

@teacher_bp.route("/teacher/mark_seen", methods=["POST"])
@teacher_required
def mark_seen():
    import json as _json
    teacher = _get_teacher()
    data = request.get_json(silent=True) or {}
    tab = data.get("tab", "")
    count = data.get("count", 0)
    if tab in ("classes", "attendance", "receipts"):
        seen = _json.loads(teacher.seen_pips or "{}")
        seen[tab] = count
        teacher.seen_pips = _json.dumps(seen)
        db.session.commit()
    return jsonify(ok=True)

@teacher_bp.route("/teacher/mark_paid/<int:receipt_id>", methods=["POST"])
@teacher_required
def paid(receipt_id):
    teacher = _get_teacher()
    if mark_receipt_paid(receipt_id, teacher.id):
        if _is_ajax():
            return jsonify(ok=True, msg=tr("ok_paid"), paid_label=tr("paid_lbl"))
        flash(tr("ok_paid"), "ok")
    return redirect(url_for("teacher.dashboard"))

@teacher_bp.route("/teacher/delete_receipt/<int:receipt_id>", methods=["POST"])
@teacher_required
def delete_receipt(receipt_id):
    receipt = Receipt.query.get(receipt_id)
    teacher = _get_teacher()
    if receipt and receipt.teacher_id == teacher.id:
        if receipt.kind == "prepaid":
            # give the classes it covered back, so they can be billed normally
            cancel_receipt(receipt_id, teacher.id)
            return jsonify(ok=True)
        db.session.delete(receipt)
        db.session.commit()
        return jsonify(ok=True)
    return jsonify(ok=False, msg="Tidak bisa hapus receipt"), 404

@teacher_bp.route("/teacher/student_records/<int:student_id>")
@teacher_required
def student_records(student_id):
    teacher = _get_teacher()
    
    records = Attendance.query.filter_by(
        student_id=student_id, teacher_id=teacher.id
    ).order_by(Attendance.date.desc()).all()
    
    unbilled_count = sum(1 for r in records if not r.billed)
    
    html = ""
    for r in records:
        ldt = to_wib(r.date)
        date_str = fmt_date(ldt)
        time_str = ldt.strftime("%H:%M")
        
        billed_val = "1" if r.billed else "0"
        status_lbl = "Billed" if r.billed else "Unbilled"
        status_cls = "bpd" if r.billed else "bup"
        note_html = f'<div style="font-size:0.85rem;color:var(--text3);margin-top:4px;">{r.note}</div>' if r.note else ''
        
        edit_btn = ""
        del_btn = ""
        if not r.billed:
            iso_str = r.date.isoformat() + "Z"
            edit_btn = f'<button type="button" class="btn bgh bsm edit-attn-btn" data-id="{r.id}" data-iso="{iso_str}" title="Edit Time">✏️ Edit</button>'
            del_btn = f'''
            <form class="del-attn-form" data-id="{r.id}" method="POST" action="{url_for('teacher.remove_attendance', att_id=r.id)}" style="margin:0">
                <button type="submit" class="btn bdel-outline bsm" title="Delete">🗑️</button>
            </form>
            '''

        html += f'''
        <div class="attn-row dt-row" id="attn-{r.id}" data-billed="{billed_val}" style="display:flex; justify-content:space-between; align-items: center; padding: 12px 16px; border-bottom: 1px solid var(--border);">
            <div>
                <div style="font-weight:600; color:var(--text);">{date_str} <span style="font-weight:400; color:var(--text2);">at {time_str} WIB</span></div>
                {note_html}
            </div>
            <div style="display:flex; gap: 6px; align-items:center;">
                <span class="{status_cls}" style="margin-right:6px;">{status_lbl}</span>
                {edit_btn}
                {del_btn}
            </div>
        </div>
        '''
        
    if not records:
        html = '<div class="empty-inline">No records found.</div>'

    return jsonify(ok=True, total=len(records), unbilled=unbilled_count, html=html)


from sqlalchemy import text

@teacher_bp.route("/teacher/run_migration")
@teacher_required
def run_migration():
    try:
        db.session.execute(text("ALTER TABLE receipt ADD COLUMN IF NOT EXISTS packet_type VARCHAR(20);"))
        db.session.execute(text("ALTER TABLE receipt ADD COLUMN IF NOT EXISTS custom_qty INTEGER;"))
        db.session.commit()
        return "✅ Migrasi database PostgreSQL berhasil! Silakan kembali ke <a href='/teacher/dashboard'>Dashboard</a>."
    except Exception as e:
        db.session.rollback()
        return f"❌ Gagal melakukan migrasi: {str(e)}"

@teacher_bp.route("/fix_db")
def fix_db():
    from sqlalchemy import text
    try:
        db.session.execute(text("ALTER TABLE receipt ADD COLUMN IF NOT EXISTS packet_type VARCHAR(20);"))
        db.session.execute(text("ALTER TABLE receipt ADD COLUMN IF NOT EXISTS custom_qty INTEGER;"))
        db.session.commit()
        return "<h1>✅ DATABASE BERHASIL DIPERBAIKI!</h1> <p>Silakan klik <a href='/teacher/dashboard'>di sini untuk ke Dashboard</a></p>"
    except Exception as e:
        db.session.rollback()
        return f"<h1>❌ Gagal:</h1> <p>{str(e)}</p>"

@teacher_bp.route("/teacher/force_receipt/<int:student_id>", methods=["POST"])
@teacher_required
def force_receipt(student_id):
    teacher = _get_teacher()
    new_receipts = generate_receipts(student_id, teacher.id, force=True)
    
    if new_receipts:
        if _is_ajax(): 
            return jsonify(ok=True, msg="Receipt berhasil di-generate secara manual!")
        flash("Receipt berhasil di-generate secara manual!", "ok")
    else:
        if _is_ajax(): 
            return jsonify(ok=False, msg="Tidak ada attendance yang belum dibayar.")
        flash("Tidak ada attendance yang belum dibayar.", "err")
        
    return redirect(url_for("teacher.dashboard"))
@teacher_bp.route('/receipt/<int:receipt_id>/cancel', methods=['POST'])
def cancel_receipt_route(receipt_id):
    # Ambil user ID dari session (support user_id maupun teacher_id)
    teacher_id = session.get('user_id') or session.get('teacher_id')
    if not teacher_id:
        flash('Silakan login terlebih dahulu.', 'warning')
        return redirect(url_for('auth.login'))

    # Cek user ke database
    teacher = (
        db.session.get(User, teacher_id)
        if hasattr(db.session, 'get')
        else User.query.get(teacher_id)
    )
    if not teacher or str(getattr(teacher, 'role', '')).lower() != 'teacher':
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('auth.login'))

    # Jalankan pembatalan receipt
    success = cancel_receipt(receipt_id, teacher_id)
    if success:
        flash(
            'Receipt berhasil dibatalkan! Sesi absensi murid telah dikembalikan.',
            'success',
        )
    else:
        flash('Gagal membatalkan receipt.', 'danger')

    return redirect(url_for('teacher.dashboard'))


# ---------------------------------------------------------------------
# Monthly recap (PDF + WhatsApp message)
# ---------------------------------------------------------------------
def _recap_for(student_id):
    from ..services.recap import build_recap, parse_month
    teacher = _get_teacher()
    student = db.session.get(User, student_id)
    if not student or student.role != "student":
        return None, None
    year, month = parse_month(request.args.get("month"))
    return build_recap(teacher, student, year, month), teacher


@teacher_bp.route("/teacher/recap/<int:student_id>.pdf")
@teacher_required
def recap_pdf(student_id):
    from ..services.recap import render_pdf, pdf_filename
    recap, _t = _recap_for(student_id)
    if recap is None:
        return jsonify(ok=False, msg="Student not found"), 404
    resp = make_response(render_pdf(recap))
    resp.headers["Content-Type"] = "application/pdf"
    disposition = "attachment" if request.args.get("download") else "inline"
    resp.headers["Content-Disposition"] = f'{disposition}; filename="{pdf_filename(recap)}"'
    resp.headers["Cache-Control"] = "no-store"
    return resp


@teacher_bp.route("/teacher/recap/<int:student_id>/info")
@teacher_required
def recap_info(student_id):
    from ..services.recap import whatsapp_text, pdf_filename, normalize_phone
    recap, _t = _recap_for(student_id)
    if recap is None:
        return jsonify(ok=False, msg="Student not found"), 404
    return jsonify(ok=True, text=whatsapp_text(recap), filename=pdf_filename(recap),
                   phone=normalize_phone(recap["student"].phone),
                   sessions=len(recap["sessions"]), outstanding=recap["outstanding"])


# ---------------------------------------------------------------------
# Insights tab (teachers only; every teacher sees only their own numbers)
# ---------------------------------------------------------------------
@teacher_bp.route("/teacher/insights")
@teacher_required
def insights():
    from ..services.insights import build_insights, idr, idr_short
    data = build_insights(_get_teacher())
    resp = make_response(render_template("teacher/_insights.html", d=data, idr=idr, idr_short=idr_short))
    resp.headers["Cache-Control"] = "no-store"
    return resp


# ---------------------------------------------------------------------
# Students without an account, paying up front, printable receipts
# ---------------------------------------------------------------------
@teacher_bp.route("/teacher/student/add", methods=["POST"])
@teacher_required
def add_managed_student():
    from ..services.prepaid import create_managed_student, PrepaidError
    data = request.get_json(silent=True) or request.form
    try:
        user = create_managed_student(_get_teacher(), data.get("name", ""), data.get("phone", ""))
    except PrepaidError as e:
        return jsonify(ok=False, msg=str(e)), 400
    return jsonify(ok=True, id=user.id, name=user.name(), phone=user.phone or "")


@teacher_bp.route("/teacher/prepay", methods=["POST"])
@teacher_required
def prepay():
    from ..services.prepaid import record_prepayment, PrepaidError
    teacher = _get_teacher()
    data = request.get_json(silent=True) or request.form
    try:
        student_id = int(data.get("student_id"))
    except (TypeError, ValueError):
        student_id = 0
    student = db.session.get(User, student_id)
    if not student:
        return jsonify(ok=False, msg="Pick a student."), 400
    paid_on = None
    raw = (data.get("paid_on") or "").strip()
    if raw:
        try:
            d = datetime.strptime(raw[:10], "%Y-%m-%d")
            paid_on = d + timedelta(hours=12) - timedelta(hours=7)      # noon WIB on that day, stored as UTC
        except ValueError:
            return jsonify(ok=False, msg="That payment date is not valid."), 400
    try:
        receipt = record_prepayment(
            teacher, student, mode=data.get("mode"), amount=data.get("amount"), paid_on=paid_on,
            method=data.get("method", ""), year=data.get("year"), month=data.get("month"),
            months=data.get("months") or 1, sessions=data.get("sessions"))
    except PrepaidError as e:
        return jsonify(ok=False, msg=str(e)), 400
    return jsonify(ok=True, receipt_id=receipt.id, pdf=url_for("teacher.receipt_pdf", receipt_id=receipt.id),
                   student=student.name(), covers=receipt.covers)


@teacher_bp.route("/teacher/student/<int:student_id>/link", methods=["POST"])
@teacher_required
def link_student(student_id):
    from ..services.prepaid import link_managed_student, PrepaidError
    teacher = _get_teacher()
    data = request.get_json(silent=True) or request.form
    managed = db.session.get(User, student_id)
    try:
        account_id = int(data.get("account_id"))
    except (TypeError, ValueError):
        account_id = 0
    account = db.session.get(User, account_id)
    if not managed or not account:
        return jsonify(ok=False, msg="Student not found."), 404
    try:
        moved = link_managed_student(teacher, managed, account)
    except PrepaidError as e:
        return jsonify(ok=False, msg=str(e)), 400
    return jsonify(ok=True, msg=f"Linked to {account.name()}", moved=moved)


@teacher_bp.route("/teacher/receipt/<int:receipt_id>.pdf")
@teacher_required
def receipt_pdf(receipt_id):
    from ..services.receipt_pdf import render_receipt_pdf, pdf_filename
    receipt = db.session.get(Receipt, receipt_id)
    if not receipt or receipt.teacher_id != _get_teacher().id:
        return jsonify(ok=False, msg="Receipt not found"), 404
    resp = make_response(render_receipt_pdf(receipt))
    resp.headers["Content-Type"] = "application/pdf"
    disposition = "attachment" if request.args.get("download") else "inline"
    resp.headers["Content-Disposition"] = f'{disposition}; filename="{pdf_filename(receipt)}"'
    resp.headers["Cache-Control"] = "no-store"
    return resp


@teacher_bp.route("/teacher/prepay/defaults")
@teacher_required
def prepay_defaults():
    """Fee and packet type of a student, to pre-fill the upfront payment form."""
    teacher = _get_teacher()
    student = db.session.get(User, request.args.get("student_id", type=int) or 0)
    if not student or student.role != "student":
        return jsonify(ok=False), 404
    fee = StudentFee.query.filter_by(teacher_id=teacher.id, student_id=student.id).first()
    return jsonify(ok=True, fee=fee.fee_idr if fee else (teacher.fee_idr or 0),
                   packet=(fee.packet_type if fee and fee.packet_type else "session"))
