-- 面试通知：面试创建/关键信息变更，以及参与人加入时通知双方。
GO
CREATE OR ALTER PROCEDURE dbo.notify_interview_participants
    @interview_id UNIQUEIDENTIFIER,
    @content NVARCHAR(MAX)
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO dbo.notification (notification_id, user_id, interview_id, content)
    SELECT NEWID(), recipients.user_id, @interview_id, @content
    FROM (
        SELECT i.user_id
        FROM dbo.interview_interviewer ii JOIN dbo.interviewer i ON i.interviewer_id = ii.interviewer_id
        WHERE ii.interview_id = @interview_id
        UNION
        SELECT u.user_id
        FROM dbo.interview_applicant ia
        JOIN dbo.application a ON a.application_id = ia.application_id
        JOIN dbo.applicant ap ON ap.applicant_id = a.applicant_id
        JOIN dbo.app_user u ON u.user_id = ap.user_id
        WHERE ia.interview_id = @interview_id AND ap.user_id IS NOT NULL
    ) recipients;
END;
GO
CREATE OR ALTER TRIGGER dbo.trg_interview_notify_change ON dbo.interview
AFTER INSERT, UPDATE AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @id UNIQUEIDENTIFIER;
    DECLARE changed CURSOR LOCAL FAST_FORWARD FOR
        SELECT i.interview_id FROM inserted i
        LEFT JOIN deleted d ON d.interview_id = i.interview_id
        WHERE d.interview_id IS NULL
           OR i.start_time <> d.start_time OR i.end_time <> d.end_time
           OR ISNULL(i.location, N'') <> ISNULL(d.location, N'')
           OR i.state <> d.state OR ISNULL(i.result, N'') <> ISNULL(d.result, N'');
    OPEN changed; FETCH NEXT FROM changed INTO @id;
    WHILE @@FETCH_STATUS = 0
    BEGIN
        EXEC dbo.notify_interview_participants @id, N'面试时间、地点或状态已更新，请查看最新安排。';
        FETCH NEXT FROM changed INTO @id;
    END;
    CLOSE changed; DEALLOCATE changed;
END;
GO
CREATE OR ALTER TRIGGER dbo.trg_interview_interviewer_notify ON dbo.interview_interviewer
AFTER INSERT AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @id UNIQUEIDENTIFIER;
    DECLARE changed CURSOR LOCAL FAST_FORWARD FOR SELECT DISTINCT interview_id FROM inserted;
    OPEN changed; FETCH NEXT FROM changed INTO @id;
    WHILE @@FETCH_STATUS = 0
    BEGIN EXEC dbo.notify_interview_participants @id, N'面试官已加入本场面试，请查看最新安排。'; FETCH NEXT FROM changed INTO @id; END;
    CLOSE changed; DEALLOCATE changed;
END;
GO
CREATE OR ALTER TRIGGER dbo.trg_interview_applicant_notify ON dbo.interview_applicant
AFTER INSERT AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO dbo.notification (notification_id, user_id, interview_id, content)
    SELECT NEWID(), i.user_id, x.interview_id, N'申请人已加入本场面试，请查看最新安排。'
    FROM inserted x
    JOIN dbo.interview_interviewer ii ON ii.interview_id = x.interview_id
    JOIN dbo.interviewer i ON i.interviewer_id = ii.interviewer_id;
END;
GO
