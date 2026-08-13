"""Local Smart Recruit API: PDF resumes are stored inside PostgreSQL or SQL Server."""
import hashlib
import os
import re
import secrets
from datetime import datetime, timezone
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, abort, jsonify, request, send_file, session

MAX_RESUME_BYTES = 10 * 1024 * 1024
PHONE_RE = re.compile(r"^[0-9]{5,30}$")
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

app = Flask(__name__, static_folder=os.path.join(ROOT, "frontend"), static_url_path="")
app.config.update(
    SECRET_KEY=os.environ.get("SESSION_SECRET", secrets.token_urlsafe(32)),
    MAX_CONTENT_LENGTH=MAX_RESUME_BYTES,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)
ENGINE = os.environ.get("DATABASE_ENGINE", "postgresql").lower()


def connect():
    if ENGINE == "postgresql":
        import psycopg
        return psycopg.connect(os.environ["POSTGRES_DSN"])
    if ENGINE == "sqlserver":
        import pyodbc
        return pyodbc.connect(os.environ["SQLSERVER_CONNECTION_STRING"])
    raise RuntimeError("DATABASE_ENGINE must be postgresql or sqlserver")


def sql(query):
    return query if ENGINE == "postgresql" else query.replace("%s", "?")


def one(query, params=()):
    with connect() as conn:
        cur = conn.cursor()
        cur.execute(sql(query), params)
        row = cur.fetchone()
        if not row:
            return None
        return dict(zip([c[0] for c in cur.description], row))


def require_applicant(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if session.get("role") != "applicant" or not session.get("user_id"):
            return jsonify(error="请以申请人身份登录。"), 401
        return fn(*args, **kwargs)
    return wrapped


def require_interview_user(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if session.get("role") not in {"applicant", "interviewer"} or not session.get("user_id"):
            return jsonify(error="请登录申请人或面试官账户。"), 401
        return fn(*args, **kwargs)
    return wrapped


def require_candidate_manager(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if session.get("role") not in {"admin", "recruiter"} or not session.get("user_id"):
            return jsonify(error="无权管理候选人信息。"), 403
        return fn(*args, **kwargs)
    return wrapped


def require_manager(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if session.get("role") not in {"admin", "recruiter"} or not session.get("user_id"):
            return jsonify(error="无权执行招聘管理操作。"), 403
        return fn(*args, **kwargs)
    return wrapped


def require_interviewer(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if session.get("role") != "interviewer" or not session.get("user_id"):
            return jsonify(error="需要面试官账户。"), 403
        return fn(*args, **kwargs)
    return wrapped


APPLICATION_TRANSITIONS = {
    "submitted": {"screening", "rejected"},
    "screening": {"pending_interview", "rejected"},
    "pending_interview": {"interviewing", "rejected"},
    "interviewing": {"hired", "rejected"},
    "hired": set(),
    "rejected": set(),
}


def candidate_payload(data):
    name = str(data.get("name", "")).strip()
    gender = str(data.get("gender", "")).strip() or None
    phone = str(data.get("phone", "")).strip() or None
    email = str(data.get("applicant_email", "")).strip().lower() or None
    if not 1 <= len(name) <= 100:
        raise ValueError("姓名长度必须在 1 至 100 个字符之间。")
    if gender not in {None, "male", "female", "other", "unspecified"}:
        raise ValueError("性别字段无效。")
    if phone and not PHONE_RE.fullmatch(phone):
        raise ValueError("联系电话格式无效。")
    if email and not EMAIL_RE.fullmatch(email):
        raise ValueError("邮箱格式无效。")
    return name, gender, phone, email


def serialize_candidate(row):
    return {key: (str(value) if key in {"applicant_id", "user_id"} and value is not None else value) for key, value in row.items()}


def serialize_ids(row):
    return {key: (str(value) if key.endswith("_id") and value is not None else value) for key, value in row.items()}


def job_payload(data):
    name = str(data.get("name", "")).strip()
    department = str(data.get("department", "")).strip() or None
    description = str(data.get("description", "")).strip() or None
    state = str(data.get("state", "open")).strip()
    if not 1 <= len(name) <= 150 or len(department or "") > 100 or len(description or "") > 10000:
        raise ValueError("职位字段长度无效。")
    if state not in {"open", "paused", "closed"}:
        raise ValueError("职位状态无效。")
    return name, department, description, state


def interview_payload(data):
    try:
        start = datetime.fromisoformat(str(data.get("start_time", "")).replace("Z", "+00:00"))
        end = datetime.fromisoformat(str(data.get("end_time", "")).replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("面试开始和结束时间必须使用 ISO 8601 格式。")
    if start.tzinfo is None or end.tzinfo is None:
        raise ValueError("面试时间必须包含时区。")
    start, end = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
    if end <= start or end - start > __import__("datetime").timedelta(hours=12):
        raise ValueError("面试结束时间必须晚于开始时间，且时长不得超过 12 小时。")
    location = str(data.get("location", "")).strip()
    mode = str(data.get("interview_mode", "")).strip()
    interview_format = str(data.get("interview_format", "")).strip()
    remark = str(data.get("remark", "")).strip() or None
    if not location or len(location) > 500 or len(remark or "") > 1000:
        raise ValueError("面试地点或备注无效。")
    if mode not in {"online", "offline"} or interview_format not in {"individual", "group"}:
        raise ValueError("面试方式或形式无效。")
    return start, end, location, mode, interview_format, remark


def unique_ids(value, field):
    if not isinstance(value, list) or not value:
        raise ValueError(f"{field}至少需要一项。")
    result = list(dict.fromkeys(str(item).strip() for item in value if str(item).strip()))
    if not result:
        raise ValueError(f"{field}至少需要一项。")
    return result


def find_conflicts(conn, interviewer_ids, application_ids, start, end, exclude_id=None):
    conflicts = {"interviewer_ids": [], "application_ids": []}
    cur = conn.cursor()
    exclusion = " AND i.interview_id <> %s" if exclude_id else ""
    extra = (exclude_id,) if exclude_id else ()
    for interviewer_id in interviewer_ids:
        query = "SELECT i.interview_id FROM interview i JOIN interview_interviewer ii ON ii.interview_id=i.interview_id WHERE ii.interviewer_id=%s AND i.state <> 'cancelled' AND i.start_time < %s AND i.end_time > %s" + exclusion
        cur.execute(sql(query), (interviewer_id, end, start) + extra)
        if cur.fetchone(): conflicts["interviewer_ids"].append(interviewer_id)
    for application_id in application_ids:
        query = "SELECT i.interview_id FROM interview i JOIN interview_applicant ia ON ia.interview_id=i.interview_id WHERE ia.application_id=%s AND i.state <> 'cancelled' AND i.start_time < %s AND i.end_time > %s" + exclusion
        cur.execute(sql(query), (application_id, end, start) + extra)
        if cur.fetchone(): conflicts["application_ids"].append(application_id)
    return conflicts


def current_interviewer_id():
    row = one("SELECT interviewer_id FROM interviewer WHERE user_id=%s", (session["user_id"],))
    if not row:
        abort(403)
    return str(row["interviewer_id"])


def owns_active_job(conn, interviewer_id, job_id):
    cur = conn.cursor()
    cur.execute(sql("SELECT 1 FROM interviewer_job_assignment WHERE interviewer_id=%s AND job_id=%s AND state='active'"), (interviewer_id, job_id))
    return cur.fetchone() is not None


@app.post("/api/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    phone, password = str(data.get("phone", "")).strip(), str(data.get("password", ""))
    if not PHONE_RE.fullmatch(phone) or not password:
        return jsonify(error="手机号或密码格式错误。"), 400
    user = one("SELECT user_id, password_hash, role, state FROM app_user WHERE phone = %s", (phone,))
    valid = False
    if user and user["state"] == "enabled":
        if ENGINE == "postgresql":
            valid = one("SELECT crypt(%s, %s) = %s AS valid", (password, user["password_hash"], user["password_hash"]))["valid"]
        else:
            import bcrypt
            valid = bcrypt.checkpw(password.encode(), str(user["password_hash"]).encode())
    if not valid:
        return jsonify(error="手机号或密码错误。"), 401
    session.clear()
    session.update(user_id=str(user["user_id"]), role=str(user["role"]))
    return jsonify(role=user["role"])


@app.post("/api/auth/logout")
def logout():
    session.clear()
    return "", 204


def current_applicant():
    applicant = one("SELECT applicant_id FROM applicant WHERE user_id = %s", (session["user_id"],))
    if not applicant:
        abort(403)
    return applicant["applicant_id"]


@app.get("/api/jobs")
def list_jobs():
    include_all = session.get("role") in {"admin", "recruiter"} and request.args.get("all") == "1"
    query = "SELECT job_id, name, department, description, state FROM job"
    if not include_all:
        query += " WHERE state = 'open'"
    query += " ORDER BY name"
    with connect() as conn:
        cur = conn.cursor(); cur.execute(sql(query)); columns = [item[0] for item in cur.description]
        rows = [serialize_ids(dict(zip(columns, row))) for row in cur.fetchall()]
    return jsonify(items=rows)


@app.post("/api/jobs")
@require_manager
def create_job():
    try:
        name, department, description, state = job_payload(request.get_json(silent=True) or {})
        with connect() as conn:
            cur = conn.cursor()
            statement = "INSERT INTO job (job_id, name, department, description, state) VALUES (gen_random_uuid(), %s, %s, %s, %s) RETURNING job_id" if ENGINE == "postgresql" else "INSERT INTO job (job_id, name, department, description, state) OUTPUT inserted.job_id VALUES (NEWID(), %s, %s, %s, %s)"
            cur.execute(sql(statement), (name, department, description, state)); job_id = cur.fetchone()[0]; conn.commit()
    except ValueError as error:
        return jsonify(error=str(error)), 400
    return jsonify(job_id=str(job_id)), 201


@app.put("/api/jobs/<job_id>")
@require_manager
def update_job(job_id):
    try:
        name, department, description, state = job_payload(request.get_json(silent=True) or {})
        with connect() as conn:
            cur = conn.cursor(); cur.execute(sql("UPDATE job SET name=%s, department=%s, description=%s, state=%s WHERE job_id=%s"), (name, department, description, state, job_id)); changed = cur.rowcount; conn.commit()
    except ValueError as error:
        return jsonify(error=str(error)), 400
    except Exception:
        return jsonify(error="职位标识无效。"), 400
    if not changed:
        return jsonify(error="职位不存在。"), 404
    return "", 204


@app.post("/api/jobs/<job_id>/applications")
@require_applicant
def create_application(job_id):
    applicant_id = current_applicant()
    try:
        with connect() as conn:
            cur = conn.cursor()
            cur.execute(sql("SELECT state FROM job WHERE job_id=%s"), (job_id,)); job = cur.fetchone()
            if not job or job[0] != "open":
                return jsonify(error="职位不存在或未开放招聘。"), 404
            statement = "INSERT INTO application (application_id, applicant_id, job_id, state) VALUES (gen_random_uuid(), %s, %s, 'submitted') RETURNING application_id" if ENGINE == "postgresql" else "INSERT INTO application (application_id, applicant_id, job_id, state) OUTPUT inserted.application_id VALUES (NEWID(), %s, %s, 'submitted')"
            cur.execute(sql(statement), (applicant_id, job_id)); application_id = cur.fetchone()[0]
            history = "INSERT INTO application_status_history (history_id, application_id, previous_state, current_state, changed_by_user_id, remark) VALUES (gen_random_uuid(), %s, NULL, 'submitted', %s, NULL)" if ENGINE == "postgresql" else "INSERT INTO application_status_history (history_id, application_id, previous_state, current_state, changed_by_user_id, remark) VALUES (NEWID(), %s, NULL, 'submitted', %s, NULL)"
            cur.execute(sql(history), (application_id, session["user_id"])); conn.commit()
    except Exception as error:
        if "unique" in str(error).lower() or "duplicate" in str(error).lower():
            return jsonify(error="你已经投递过该职位。"), 409
        return jsonify(error="投递失败。"), 400
    return jsonify(application_id=str(application_id), state="submitted"), 201


@app.get("/api/applications")
def list_applications():
    role = session.get("role")
    if role not in {"applicant", "admin", "recruiter"}:
        return jsonify(error="无权查看投递记录。"), 403
    params = []
    where = ""
    if role == "applicant":
        where = " WHERE ap.user_id = %s"; params.append(session["user_id"])
    query = "SELECT a.application_id, a.applicant_id, a.job_id, a.state, a.applied_at, a.remark, ap.name AS applicant_name, j.name AS job_name, j.department FROM application a JOIN applicant ap ON ap.applicant_id=a.applicant_id JOIN job j ON j.job_id=a.job_id" + where + " ORDER BY a.applied_at DESC"
    with connect() as conn:
        cur = conn.cursor(); cur.execute(sql(query), tuple(params)); columns = [item[0] for item in cur.description]
        rows = [serialize_ids(dict(zip(columns, row))) for row in cur.fetchall()]
    return jsonify(items=rows)


@app.get("/api/applications/<application_id>/history")
def application_history(application_id):
    role = session.get("role")
    if role not in {"applicant", "admin", "recruiter"}:
        return jsonify(error="无权查看状态历史。"), 403
    ownership = "" if role in {"admin", "recruiter"} else " AND EXISTS (SELECT 1 FROM applicant ap WHERE ap.applicant_id=a.applicant_id AND ap.user_id=%s)"
    params = [application_id] + ([session["user_id"]] if role == "applicant" else [])
    check = one("SELECT a.application_id FROM application a WHERE a.application_id=%s" + ownership, tuple(params))
    if not check:
        return jsonify(error="投递记录不存在。"), 404
    query = "SELECT h.history_id, h.previous_state, h.current_state, h.remark, h.changed_at, u.name AS changed_by_name FROM application_status_history h LEFT JOIN app_user u ON u.user_id=h.changed_by_user_id WHERE h.application_id=%s ORDER BY h.changed_at ASC"
    with connect() as conn:
        cur = conn.cursor(); cur.execute(sql(query), (application_id,)); columns = [item[0] for item in cur.description]
        rows = [serialize_ids(dict(zip(columns, row))) for row in cur.fetchall()]
    return jsonify(items=rows)


@app.post("/api/applications/<application_id>/state")
@require_manager
def change_application_state(application_id):
    data = request.get_json(silent=True) or {}; target = str(data.get("state", "")).strip(); remark = str(data.get("remark", "")).strip() or None
    if target not in APPLICATION_TRANSITIONS or len(remark or "") > 2000:
        return jsonify(error="目标状态或备注无效。"), 400
    try:
        with connect() as conn:
            cur = conn.cursor(); cur.execute(sql("SELECT state, applicant_id FROM application WHERE application_id=%s"), (application_id,)); application = cur.fetchone()
            if not application:
                return jsonify(error="投递记录不存在。"), 404
            previous, applicant_id = application
            if target not in APPLICATION_TRANSITIONS[previous]:
                return jsonify(error=f"不允许从 {previous} 变更到 {target}。"), 409
            cur.execute(sql("UPDATE application SET state=%s, remark=%s WHERE application_id=%s"), (target, remark, application_id))
            statement = "INSERT INTO application_status_history (history_id, application_id, previous_state, current_state, changed_by_user_id, remark) VALUES (gen_random_uuid(), %s, %s, %s, %s, %s)" if ENGINE == "postgresql" else "INSERT INTO application_status_history (history_id, application_id, previous_state, current_state, changed_by_user_id, remark) VALUES (NEWID(), %s, %s, %s, %s, %s)"
            cur.execute(sql(statement), (application_id, previous, target, session["user_id"], remark))
            notification = "INSERT INTO notification (notification_id, user_id, application_id, content) SELECT gen_random_uuid(), user_id, %s, %s FROM applicant WHERE applicant_id=%s AND user_id IS NOT NULL" if ENGINE == "postgresql" else "INSERT INTO notification (notification_id, user_id, application_id, content) SELECT NEWID(), user_id, %s, %s FROM applicant WHERE applicant_id=%s AND user_id IS NOT NULL"
            cur.execute(sql(notification), (application_id, f"你的投递状态已更新为：{target}。", applicant_id)); conn.commit()
    except Exception:
        return jsonify(error="状态更新失败。"), 400
    return jsonify(previous_state=previous, current_state=target)


def validate_interview_links(conn, interviewer_ids, application_ids):
    cur = conn.cursor()
    for interviewer_id in interviewer_ids:
        cur.execute(sql("SELECT interviewer_id FROM interviewer WHERE interviewer_id=%s"), (interviewer_id,))
        if not cur.fetchone():
            raise ValueError("包含不存在的面试官。")
    for application_id in application_ids:
        cur.execute(sql("SELECT application_id, state FROM application WHERE application_id=%s"), (application_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError("包含不存在的投递记录。")
        if row[1] not in {"pending_interview", "interviewing"}:
            raise ValueError("申请人投递必须处于待面试或面试中状态。")


@app.post("/api/interviews")
@require_manager
def create_interview():
    try:
        data = request.get_json(silent=True) or {}
        start, end, location, mode, interview_format, remark = interview_payload(data)
        interviewer_ids = unique_ids(data.get("interviewer_ids"), "面试官")
        application_ids = unique_ids(data.get("application_ids"), "申请人投递")
        with connect() as conn:
            validate_interview_links(conn, interviewer_ids, application_ids)
            conflicts = find_conflicts(conn, interviewer_ids, application_ids, start, end)
            if conflicts["interviewer_ids"] or conflicts["application_ids"]:
                return jsonify(error="存在面试时间冲突。", conflicts=conflicts), 409
            cur = conn.cursor()
            insert = "INSERT INTO interview (interview_id, start_time, end_time, location, interview_mode, interview_format, state, remark) VALUES (gen_random_uuid(), %s, %s, %s, %s, %s, 'pending', %s) RETURNING interview_id" if ENGINE == "postgresql" else "INSERT INTO interview (interview_id, start_time, end_time, location, interview_mode, interview_format, state, remark) OUTPUT inserted.interview_id VALUES (NEWID(), %s, %s, %s, %s, %s, 'pending', %s)"
            cur.execute(sql(insert), (start, end, location, mode, interview_format, remark)); interview_id = cur.fetchone()[0]
            for interviewer_id in interviewer_ids:
                cur.execute(sql("INSERT INTO interview_interviewer (interview_id, interviewer_id) VALUES (%s, %s)"), (interview_id, interviewer_id))
            for application_id in application_ids:
                cur.execute(sql("INSERT INTO interview_applicant (interview_id, application_id) VALUES (%s, %s)"), (interview_id, application_id))
            conn.commit()
    except ValueError as error:
        return jsonify(error=str(error)), 400
    except Exception:
        return jsonify(error="创建面试失败。"), 400
    return jsonify(interview_id=str(interview_id), state="pending"), 201


@app.get("/api/interviews")
def list_interviews():
    role = session.get("role")
    if role not in {"admin", "recruiter", "applicant", "interviewer"}:
        return jsonify(error="无权查看面试安排。"), 403
    params, where = [], ""
    if role == "applicant":
        where = " WHERE EXISTS (SELECT 1 FROM interview_applicant ia JOIN application a ON a.application_id=ia.application_id JOIN applicant ap ON ap.applicant_id=a.applicant_id WHERE ia.interview_id=i.interview_id AND ap.user_id=%s)"; params.append(session["user_id"])
    elif role == "interviewer":
        where = " WHERE EXISTS (SELECT 1 FROM interview_interviewer ii JOIN interviewer iv ON iv.interviewer_id=ii.interviewer_id WHERE ii.interview_id=i.interview_id AND iv.user_id=%s)"; params.append(session["user_id"])
    query = "SELECT i.interview_id, i.start_time, i.end_time, i.location, i.interview_mode, i.interview_format, i.state, i.result, i.remark FROM interview i" + where + " ORDER BY i.start_time"
    with connect() as conn:
        cur = conn.cursor(); cur.execute(sql(query), tuple(params)); columns = [item[0] for item in cur.description]
        items = [serialize_ids(dict(zip(columns, row))) for row in cur.fetchall()]
    return jsonify(items=items)


@app.get("/api/interviewers")
@require_manager
def list_interviewers():
    with connect() as conn:
        cur = conn.cursor()
        cur.execute(sql("SELECT interviewer_id, name, department FROM interviewer ORDER BY name"))
        columns = [item[0] for item in cur.description]
        items = [serialize_ids(dict(zip(columns, row))) for row in cur.fetchall()]
    return jsonify(items=items)


@app.put("/api/interviews/<interview_id>")
@require_manager
def reschedule_interview(interview_id):
    try:
        data = request.get_json(silent=True) or {}
        start, end, location, mode, interview_format, remark = interview_payload(data)
        with connect() as conn:
            cur = conn.cursor(); cur.execute(sql("SELECT state FROM interview WHERE interview_id=%s"), (interview_id,)); row = cur.fetchone()
            if not row:
                return jsonify(error="面试不存在。"), 404
            if row[0] in {"cancelled", "completed"}:
                return jsonify(error="已取消或已结束的面试不能改期。"), 409
            cur.execute(sql("SELECT interviewer_id FROM interview_interviewer WHERE interview_id=%s"), (interview_id,)); interviewer_ids = [str(item[0]) for item in cur.fetchall()]
            cur.execute(sql("SELECT application_id FROM interview_applicant WHERE interview_id=%s"), (interview_id,)); application_ids = [str(item[0]) for item in cur.fetchall()]
            conflicts = find_conflicts(conn, interviewer_ids, application_ids, start, end, interview_id)
            if conflicts["interviewer_ids"] or conflicts["application_ids"]:
                return jsonify(error="存在面试时间冲突。", conflicts=conflicts), 409
            cur.execute(sql("UPDATE interview SET start_time=%s, end_time=%s, location=%s, interview_mode=%s, interview_format=%s, remark=%s, state='confirmed' WHERE interview_id=%s"), (start, end, location, mode, interview_format, remark, interview_id)); conn.commit()
    except ValueError as error:
        return jsonify(error=str(error)), 400
    except Exception:
        return jsonify(error="改期失败。"), 400
    return jsonify(interview_id=interview_id, state="confirmed")


@app.post("/api/interviews/<interview_id>/cancel")
@require_manager
def cancel_interview(interview_id):
    remark = str((request.get_json(silent=True) or {}).get("remark", "")).strip() or None
    if len(remark or "") > 1000:
        return jsonify(error="取消说明过长。"), 400
    try:
        with connect() as conn:
            cur = conn.cursor(); cur.execute(sql("SELECT state FROM interview WHERE interview_id=%s"), (interview_id,)); row = cur.fetchone()
            if not row:
                return jsonify(error="面试不存在。"), 404
            if row[0] in {"cancelled", "completed"}:
                return jsonify(error="该面试不能取消。"), 409
            cur.execute(sql("UPDATE interview SET state='cancelled', remark=%s WHERE interview_id=%s"), (remark, interview_id)); conn.commit()
    except Exception:
        return jsonify(error="取消面试失败。"), 400
    return jsonify(interview_id=interview_id, state="cancelled")


@app.get("/api/candidates")
@require_candidate_manager
def list_candidates():
    query_text = str(request.args.get("q", "")).strip()
    page = max(1, min(int(request.args.get("page", 1)), 100000))
    page_size = max(1, min(int(request.args.get("page_size", 20)), 100))
    values = []
    where = ""
    if query_text:
        where = " WHERE LOWER(a.name) LIKE LOWER(%s) OR a.phone LIKE %s OR LOWER(COALESCE(a.applicant_email, '')) LIKE LOWER(%s)"
        like = f"%{query_text}%"
        values.extend([like, like, like])
    base = " FROM applicant a LEFT JOIN resume_file rf ON rf.applicant_id = a.applicant_id"
    with connect() as conn:
        cur = conn.cursor()
        cur.execute(sql("SELECT COUNT(*)" + base + where), tuple(values))
        total = cur.fetchone()[0]
        query = "SELECT a.applicant_id, a.user_id, a.name, a.gender, a.phone, a.applicant_email, a.created_at, rf.original_filename, rf.file_size" + base + where + " ORDER BY a.created_at DESC"
        if ENGINE == "postgresql":
            query += " LIMIT %s OFFSET %s"
        else:
            query += " OFFSET %s ROWS FETCH NEXT %s ROWS ONLY"
        offset = (page - 1) * page_size
        params = tuple(values + ([page_size, offset] if ENGINE == "postgresql" else [offset, page_size]))
        cur.execute(sql(query), params)
        columns = [column[0] for column in cur.description]
        items = [serialize_candidate(dict(zip(columns, row))) for row in cur.fetchall()]
    return jsonify(items=items, total=total, page=page, page_size=page_size)


@app.post("/api/candidates")
@require_candidate_manager
def create_candidate():
    try:
        name, gender, phone, email = candidate_payload(request.get_json(silent=True) or {})
        with connect() as conn:
            cur = conn.cursor()
            if ENGINE == "postgresql":
                cur.execute("INSERT INTO applicant (applicant_id, name, gender, phone, applicant_email) VALUES (gen_random_uuid(), %s, %s, %s, %s) RETURNING applicant_id", (name, gender, phone, email))
                applicant_id = cur.fetchone()[0]
            else:
                applicant_id = None
                cur.execute("INSERT INTO applicant (applicant_id, name, gender, phone, applicant_email) OUTPUT inserted.applicant_id VALUES (NEWID(), ?, ?, ?, ?)", (name, gender, phone, email))
                applicant_id = cur.fetchone()[0]
            conn.commit()
    except ValueError as error:
        return jsonify(error=str(error)), 400
    return jsonify(applicant_id=str(applicant_id)), 201


@app.get("/api/candidates/<applicant_id>")
@require_candidate_manager
def get_candidate(applicant_id):
    row = one("SELECT a.applicant_id, a.user_id, a.name, a.gender, a.phone, a.applicant_email, a.created_at, rf.original_filename, rf.file_size FROM applicant a LEFT JOIN resume_file rf ON rf.applicant_id = a.applicant_id WHERE a.applicant_id = %s", (applicant_id,))
    if not row:
        return jsonify(error="候选人不存在。"), 404
    return jsonify(serialize_candidate(row))


@app.put("/api/candidates/<applicant_id>")
@require_candidate_manager
def update_candidate(applicant_id):
    try:
        name, gender, phone, email = candidate_payload(request.get_json(silent=True) or {})
        with connect() as conn:
            cur = conn.cursor()
            cur.execute(sql("UPDATE applicant SET name = %s, gender = %s, phone = %s, applicant_email = %s WHERE applicant_id = %s"), (name, gender, phone, email, applicant_id))
            changed = cur.rowcount
            conn.commit()
    except ValueError as error:
        return jsonify(error=str(error)), 400
    except Exception:
        return jsonify(error="候选人标识无效。"), 400
    if not changed:
        return jsonify(error="候选人不存在。"), 404
    return "", 204


@app.get("/api/admin/users")
@require_manager
def admin_users():
    with connect() as conn:
        cur = conn.cursor(); cur.execute(sql("SELECT user_id, name, phone, role, state FROM app_user ORDER BY name")); cols=[c[0] for c in cur.description]
        return jsonify(items=[serialize_ids(dict(zip(cols,row))) for row in cur.fetchall()])


@app.post("/api/admin/users/<user_id>/state")
@require_manager
def admin_user_state(user_id):
    state=str((request.get_json(silent=True) or {}).get("state", ""))
    if state not in {"enabled","disabled"}: return jsonify(error="账号状态无效。"),400
    with connect() as conn:
        cur=conn.cursor();cur.execute(sql("UPDATE app_user SET state=%s WHERE user_id=%s"),(state,user_id));changed=cur.rowcount;conn.commit()
    return ("",204) if changed else (jsonify(error="用户不存在。"),404)


@app.get("/api/admin/assignments")
@require_manager
def admin_assignments():
    query="SELECT x.assignment_id,x.interviewer_id,x.job_id,x.source,x.state,x.requested_at,x.confirmed_at,i.name AS interviewer_name,j.name AS job_name FROM interviewer_job_assignment x JOIN interviewer i ON i.interviewer_id=x.interviewer_id JOIN job j ON j.job_id=x.job_id ORDER BY x.requested_at DESC"
    with connect() as conn:
        cur=conn.cursor();cur.execute(sql(query));cols=[c[0] for c in cur.description]
        return jsonify(items=[serialize_ids(dict(zip(cols,row))) for row in cur.fetchall()])


@app.post("/api/admin/assignments")
@require_manager
def invite_interviewer():
    data=request.get_json(silent=True) or {}; interviewer_id=str(data.get("interviewer_id",""));job_id=str(data.get("job_id",""))
    try:
        with connect() as conn:
            cur=conn.cursor();cur.execute(sql("SELECT 1 FROM interviewer WHERE interviewer_id=%s"),(interviewer_id,));ok_i=cur.fetchone();cur.execute(sql("SELECT 1 FROM job WHERE job_id=%s"),(job_id,));ok_j=cur.fetchone()
            if not ok_i or not ok_j:return jsonify(error="面试官或职位不存在。"),404
            insert="INSERT INTO interviewer_job_assignment (assignment_id,interviewer_id,job_id,source,state) VALUES (gen_random_uuid(),%s,%s,'admin_invitation','pending_interviewer_confirmation') RETURNING assignment_id" if ENGINE=='postgresql' else "INSERT INTO interviewer_job_assignment (assignment_id,interviewer_id,job_id,source,state) OUTPUT inserted.assignment_id VALUES (NEWID(),%s,%s,'admin_invitation','pending_interviewer_confirmation')"
            cur.execute(sql(insert),(interviewer_id,job_id));assignment_id=cur.fetchone()[0];conn.commit()
    except Exception as error:
        # A uniqueness violation is expected when the same interviewer already
        # has an assignment for this job. Other database failures must not be
        # presented as a duplicate assignment.
        if "duplicate" in str(error).lower() or "unique" in str(error).lower():
            return jsonify(error="该职位分配已存在。"),409
        return jsonify(error="创建职位分配失败。"),400
    return jsonify(assignment_id=str(assignment_id)),201


@app.post("/api/admin/assignments/<assignment_id>/revoke")
@require_manager
def revoke_assignment(assignment_id):
    with connect() as conn:
        cur=conn.cursor();cur.execute(sql("UPDATE interviewer_job_assignment SET state='revoked' WHERE assignment_id=%s AND state IN ('pending_interviewer_confirmation','active')"),(assignment_id,));changed=cur.rowcount;conn.commit()
    return ("",204) if changed else (jsonify(error="分配不存在或不可撤销。"),404)


@app.get("/api/admin/notifications")
@require_manager
def admin_notifications():
    with connect() as conn:
        cur=conn.cursor();cur.execute(sql("SELECT n.notification_id,n.user_id,n.application_id,n.interview_id,n.content,n.state,n.created_at,u.name AS recipient_name FROM notification n JOIN app_user u ON u.user_id=n.user_id ORDER BY n.created_at DESC LIMIT %s" if ENGINE=='postgresql' else "SELECT TOP 100 n.notification_id,n.user_id,n.application_id,n.interview_id,n.content,n.state,n.created_at,u.name AS recipient_name FROM notification n JOIN app_user u ON u.user_id=n.user_id ORDER BY n.created_at DESC"), (100,) if ENGINE=='postgresql' else ());cols=[c[0] for c in cur.description]
        return jsonify(items=[serialize_ids(dict(zip(cols,row))) for row in cur.fetchall()])


@app.get("/api/interviewer/jobs")
@require_interviewer
def interviewer_jobs():
    interviewer_id=current_interviewer_id();query="SELECT j.job_id,j.name,j.department,j.description,j.state,COUNT(a.application_id) AS application_count FROM interviewer_job_assignment x JOIN job j ON j.job_id=x.job_id LEFT JOIN application a ON a.job_id=j.job_id WHERE x.interviewer_id=%s AND x.state='active' GROUP BY j.job_id,j.name,j.department,j.description,j.state ORDER BY j.name"
    with connect() as conn:
        cur=conn.cursor();cur.execute(sql(query),(interviewer_id,));cols=[c[0] for c in cur.description];return jsonify(items=[serialize_ids(dict(zip(cols,row))) for row in cur.fetchall()])


@app.get("/api/interviewer/assignments")
@require_interviewer
def interviewer_assignments():
    interviewer_id=current_interviewer_id();query="SELECT x.assignment_id,x.job_id,x.source,x.state,x.requested_at,j.name AS job_name,j.department FROM interviewer_job_assignment x JOIN job j ON j.job_id=x.job_id WHERE x.interviewer_id=%s ORDER BY x.requested_at DESC"
    with connect() as conn:
        cur=conn.cursor();cur.execute(sql(query),(interviewer_id,));cols=[c[0] for c in cur.description];return jsonify(items=[serialize_ids(dict(zip(cols,row))) for row in cur.fetchall()])


@app.post("/api/interviewer/assignments/<assignment_id>/decision")
@require_interviewer
def interviewer_assignment_decision(assignment_id):
    decision=str((request.get_json(silent=True) or {}).get('decision',''))
    if decision not in {'accept','reject'}:return jsonify(error='决定无效。'),400
    interviewer_id=current_interviewer_id();state='active' if decision=='accept' else 'rejected'
    with connect() as conn:
        cur=conn.cursor();cur.execute(sql("UPDATE interviewer_job_assignment SET state=%s,confirmed_at=CURRENT_TIMESTAMP WHERE assignment_id=%s AND interviewer_id=%s AND state='pending_interviewer_confirmation'"),(state,assignment_id,interviewer_id));changed=cur.rowcount;conn.commit()
    return (jsonify(state=state),200) if changed else (jsonify(error='邀请不存在或已处理。'),404)


@app.get("/api/interviewer/jobs/<job_id>/applications")
@require_interviewer
def interviewer_job_applications(job_id):
    interviewer_id=current_interviewer_id()
    with connect() as conn:
        if not owns_active_job(conn,interviewer_id,job_id):return jsonify(error="无权访问该职位。"),403
        cur=conn.cursor();q="SELECT a.application_id,a.state,a.applied_at,a.remark,ap.applicant_id,ap.name,ap.phone,ap.applicant_email,rf.original_filename FROM application a JOIN applicant ap ON ap.applicant_id=a.applicant_id LEFT JOIN resume_file rf ON rf.applicant_id=ap.applicant_id WHERE a.job_id=%s ORDER BY a.applied_at DESC";cur.execute(sql(q),(job_id,));cols=[c[0] for c in cur.description]
        return jsonify(items=[serialize_ids(dict(zip(cols,row))) for row in cur.fetchall()])


@app.put("/api/interviewer/jobs/<job_id>/description")
@require_interviewer
def interviewer_update_description(job_id):
    description=str((request.get_json(silent=True) or {}).get("description","")).strip()
    if len(description)>10000:return jsonify(error="职位说明过长。"),400
    interviewer_id=current_interviewer_id()
    with connect() as conn:
        if not owns_active_job(conn,interviewer_id,job_id):return jsonify(error="无权编辑该职位。"),403
        cur=conn.cursor();cur.execute(sql("UPDATE job SET description=%s WHERE job_id=%s"),(description or None,job_id));conn.commit()
    return "",204


@app.get("/api/interviewer/applications/<application_id>/resume")
@require_interviewer
def interviewer_download_resume(application_id):
    interviewer_id=current_interviewer_id()
    query="SELECT rf.original_filename,rf.content,rf.content_type FROM application a JOIN resume_file rf ON rf.applicant_id=a.applicant_id WHERE a.application_id=%s AND EXISTS (SELECT 1 FROM interviewer_job_assignment x WHERE x.interviewer_id=%s AND x.job_id=a.job_id AND x.state='active')"
    row=one(query,(application_id,interviewer_id))
    if not row:return jsonify(error="简历不存在或无权访问。"),404
    from io import BytesIO
    return send_file(BytesIO(bytes(row["content"])),mimetype=row["content_type"],as_attachment=True,download_name=row["original_filename"],max_age=0)


@app.post("/api/interviewer/applications/<application_id>/state")
@require_interviewer
def interviewer_change_application_state(application_id):
    target=str((request.get_json(silent=True) or {}).get("state","")).strip()
    if target not in {"screening","pending_interview","rejected"}:return jsonify(error="面试官不允许变更到该状态。"),400
    interviewer_id=current_interviewer_id()
    with connect() as conn:
        cur=conn.cursor();cur.execute(sql("SELECT a.state,a.applicant_id,a.job_id FROM application a WHERE a.application_id=%s"),(application_id,));row=cur.fetchone()
        if not row:return jsonify(error="投递不存在。"),404
        previous,applicant_id,job_id=row
        if not owns_active_job(conn,interviewer_id,str(job_id)):return jsonify(error="无权处理该投递。"),403
        if target not in APPLICATION_TRANSITIONS[previous]:return jsonify(error="状态流转不合法。"),409
        cur.execute(sql("UPDATE application SET state=%s WHERE application_id=%s"),(target,application_id))
        history="INSERT INTO application_status_history (history_id,application_id,previous_state,current_state,changed_by_user_id) VALUES (gen_random_uuid(),%s,%s,%s,%s)" if ENGINE=='postgresql' else "INSERT INTO application_status_history (history_id,application_id,previous_state,current_state,changed_by_user_id) VALUES (NEWID(),%s,%s,%s,%s)"
        cur.execute(sql(history),(application_id,previous,target,session['user_id']))
        notification="INSERT INTO notification (notification_id,user_id,application_id,content) SELECT gen_random_uuid(),user_id,%s,%s FROM applicant WHERE applicant_id=%s AND user_id IS NOT NULL" if ENGINE=='postgresql' else "INSERT INTO notification (notification_id,user_id,application_id,content) SELECT NEWID(),user_id,%s,%s FROM applicant WHERE applicant_id=%s AND user_id IS NOT NULL"
        cur.execute(sql(notification),(application_id,f"你的投递状态已更新为：{target}。",applicant_id));conn.commit()
    return jsonify(previous_state=previous,current_state=target)


@app.post("/api/interviewer/interviews")
@require_interviewer
def interviewer_create_interview():
    try:
        data=request.get_json(silent=True) or {};start,end,location,mode,interview_format,remark=interview_payload(data);interviewer_id=current_interviewer_id();application_ids=unique_ids(data.get('application_ids'),'申请人投递');interviewer_ids=list(dict.fromkeys(str(item).strip() for item in data.get('interviewer_ids',[]) if str(item).strip()))
        if interviewer_id not in interviewer_ids: interviewer_ids.append(interviewer_id)
        with connect() as conn:
            cur=conn.cursor();cur.execute(sql("SELECT DISTINCT job_id FROM application WHERE application_id IN (" + ",".join(["%s"]*len(application_ids)) + ")"),tuple(application_ids));job_ids=[str(x[0]) for x in cur.fetchall()]
            if len(job_ids)!=1 or not owns_active_job(conn,interviewer_id,job_ids[0]):return jsonify(error="只能为本人负责职位的投递安排面试。"),403
            validate_interview_links(conn,interviewer_ids,application_ids);conflicts=find_conflicts(conn,interviewer_ids,application_ids,start,end)
            if conflicts['interviewer_ids'] or conflicts['application_ids']:return jsonify(error="存在面试时间冲突。",conflicts=conflicts),409
            insert="INSERT INTO interview (interview_id,start_time,end_time,location,interview_mode,interview_format,state,remark) VALUES (gen_random_uuid(),%s,%s,%s,%s,%s,'pending',%s) RETURNING interview_id" if ENGINE=='postgresql' else "INSERT INTO interview (interview_id,start_time,end_time,location,interview_mode,interview_format,state,remark) OUTPUT inserted.interview_id VALUES (NEWID(),%s,%s,%s,%s,%s,'pending',%s)"
            cur.execute(sql(insert),(start,end,location,mode,interview_format,remark));interview_id=cur.fetchone()[0]
            for iid in interviewer_ids:cur.execute(sql("INSERT INTO interview_interviewer (interview_id,interviewer_id) VALUES (%s,%s)"),(interview_id,iid))
            history="INSERT INTO application_status_history (history_id,application_id,previous_state,current_state,changed_by_user_id) VALUES (gen_random_uuid(),%s,%s,%s,%s)" if ENGINE=='postgresql' else "INSERT INTO application_status_history (history_id,application_id,previous_state,current_state,changed_by_user_id) VALUES (NEWID(),%s,%s,%s,%s)"
            for aid in application_ids:
                cur.execute(sql("SELECT state FROM application WHERE application_id=%s"),(aid,)); previous=cur.fetchone()[0]
                cur.execute(sql("INSERT INTO interview_applicant (interview_id,application_id) VALUES (%s,%s)"),(interview_id,aid))
                cur.execute(sql("UPDATE application SET state='interviewing' WHERE application_id=%s"),(aid,))
                cur.execute(sql(history),(aid,previous,'interviewing',session['user_id']))
            conn.commit()
    except ValueError as e:return jsonify(error=str(e)),400
    except Exception:return jsonify(error="安排面试失败。"),400
    return jsonify(interview_id=str(interview_id)),201


@app.get("/api/resume")
@require_applicant
def resume_metadata():
    row = one("SELECT original_filename, file_size, sha256, uploaded_at FROM resume_file WHERE applicant_id = %s", (current_applicant(),))
    return jsonify(row or {"uploaded": False})


@app.post("/api/resume")
@require_applicant
def upload_resume():
    file = request.files.get("resume")
    if not file or not file.filename:
        return jsonify(error="请选择 PDF 文件。"), 400
    filename = os.path.basename(file.filename)
    if not filename.lower().endswith(".pdf") or file.mimetype not in {"application/pdf", "application/octet-stream"}:
        return jsonify(error="仅支持 PDF 文件。"), 400
    content = file.read(MAX_RESUME_BYTES + 1)
    if not content.startswith(b"%PDF-"):
        return jsonify(error="文件内容不是有效的 PDF。"), 400
    if not content or len(content) > MAX_RESUME_BYTES:
        return jsonify(error="PDF 文件大小必须在 1 B 到 10 MB 之间。"), 400
    applicant_id = current_applicant()
    digest = hashlib.sha256(content).hexdigest()
    with connect() as conn:
        cur = conn.cursor()
        existing = one("SELECT resume_id FROM resume_file WHERE applicant_id = %s", (applicant_id,))
        if existing:
            cur.execute(sql("UPDATE resume_file SET original_filename=%s, content_type=%s, file_size=%s, content=%s, sha256=%s, uploaded_at=CURRENT_TIMESTAMP WHERE applicant_id=%s"), (filename, "application/pdf", len(content), content, digest, applicant_id))
        else:
            cur.execute(sql("INSERT INTO resume_file (resume_id, applicant_id, original_filename, content_type, file_size, content, sha256) VALUES (gen_random_uuid(), %s, %s, %s, %s, %s, %s)" if ENGINE == "postgresql" else "INSERT INTO resume_file (resume_id, applicant_id, original_filename, content_type, file_size, content, sha256) VALUES (NEWID(), %s, %s, %s, %s, %s, %s)"), (applicant_id, filename, "application/pdf", len(content), content, digest))
        conn.commit()
    return jsonify(original_filename=filename, file_size=len(content), sha256=digest), 201


@app.get("/api/resume/download")
@require_applicant
def download_resume():
    row = one("SELECT original_filename, content, content_type FROM resume_file WHERE applicant_id = %s", (current_applicant(),))
    if not row:
        abort(404)
    from io import BytesIO
    return send_file(BytesIO(bytes(row["content"])), mimetype=row["content_type"], as_attachment=True, download_name=row["original_filename"], max_age=0)


@app.get("/api/notifications")
@require_interview_user
def list_notifications():
    unread_only = request.args.get("unread") == "1"
    query = "SELECT notification_id, interview_id, application_id, content, state, created_at FROM notification WHERE user_id = %s"
    if unread_only:
        query += " AND state = 'unread'"
    query += " ORDER BY created_at DESC"
    with connect() as conn:
        cur = conn.cursor()
        cur.execute(sql(query), (session["user_id"],))
        columns = [column[0] for column in cur.description]
        rows = [dict(zip(columns, row)) for row in cur.fetchall()]
    return jsonify(items=rows, unread_count=sum(item["state"] == "unread" for item in rows))


@app.post("/api/notifications/<notification_id>/read")
@require_interview_user
def mark_notification_read(notification_id):
    try:
        with connect() as conn:
            cur = conn.cursor()
            cur.execute(sql("UPDATE notification SET state = 'read' WHERE notification_id = %s AND user_id = %s"), (notification_id, session["user_id"]))
            changed = cur.rowcount
            conn.commit()
    except Exception:
        return jsonify(error="通知标识无效。"), 400
    if not changed:
        return jsonify(error="通知不存在。"), 404
    return "", 204


@app.get("/")
def root():
    return app.send_static_file("auth.html")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=False)
