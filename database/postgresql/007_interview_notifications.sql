-- 面试通知：面试创建/关键信息变更，以及参与人加入时通知双方。
CREATE OR REPLACE FUNCTION notify_interview_participants(p_interview_id UUID, p_content TEXT)
RETURNS VOID LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO notification (user_id, interview_id, content)
    SELECT DISTINCT i.user_id, p_interview_id, p_content
    FROM interview_interviewer ii
    JOIN interviewer i ON i.interviewer_id = ii.interviewer_id
    WHERE ii.interview_id = p_interview_id
    UNION
    SELECT DISTINCT u.user_id, p_interview_id, p_content
    FROM interview_applicant ia
    JOIN application a ON a.application_id = ia.application_id
    JOIN applicant ap ON ap.applicant_id = a.applicant_id
    JOIN app_user u ON u.user_id = ap.user_id
    WHERE ia.interview_id = p_interview_id AND ap.user_id IS NOT NULL;
END;
$$;

CREATE OR REPLACE FUNCTION trg_interview_notify_change()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        PERFORM notify_interview_participants(NEW.interview_id, '已创建一场面试，请留意面试安排。');
    ELSIF OLD.start_time IS DISTINCT FROM NEW.start_time
       OR OLD.end_time IS DISTINCT FROM NEW.end_time
       OR OLD.location IS DISTINCT FROM NEW.location
       OR OLD.state IS DISTINCT FROM NEW.state
       OR OLD.result IS DISTINCT FROM NEW.result THEN
        PERFORM notify_interview_participants(NEW.interview_id, '面试时间、地点或状态已更新，请查看最新安排。');
    END IF;
    RETURN NEW;
END;
$$;

CREATE OR REPLACE FUNCTION trg_interview_interviewer_notify()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    PERFORM notify_interview_participants(NEW.interview_id, '面试官已加入本场面试，请查看最新安排。');
    RETURN NEW;
END;
$$;

CREATE OR REPLACE FUNCTION trg_interview_applicant_notify()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO notification (user_id, interview_id, content)
    SELECT DISTINCT i.user_id, NEW.interview_id, '申请人已加入本场面试，请查看最新安排。'
    FROM interview_interviewer ii
    JOIN interviewer i ON i.interviewer_id = ii.interviewer_id
    WHERE ii.interview_id = NEW.interview_id;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_interview_notify_change ON interview;
CREATE TRIGGER trg_interview_notify_change AFTER INSERT OR UPDATE ON interview
FOR EACH ROW EXECUTE FUNCTION trg_interview_notify_change();

DROP TRIGGER IF EXISTS trg_interview_interviewer_notify ON interview_interviewer;
CREATE TRIGGER trg_interview_interviewer_notify AFTER INSERT ON interview_interviewer
FOR EACH ROW EXECUTE FUNCTION trg_interview_interviewer_notify();

DROP TRIGGER IF EXISTS trg_interview_applicant_notify ON interview_applicant;
CREATE TRIGGER trg_interview_applicant_notify AFTER INSERT ON interview_applicant
FOR EACH ROW EXECUTE FUNCTION trg_interview_applicant_notify();
