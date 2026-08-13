# Smart Recruit ER 初稿

## 用户/user

(user_id, name, phone, password_hash, role, state)

user_id: 系统用户编号，唯一标识
name: 用户姓名
phone: 手机号，唯一登录标识
password_hash: 使用 Argon2 或 bcrypt 生成的密码哈希，不保存明文密码，也不使用可逆加密
role: 用户角色（管理员、招聘人员、面试官、申请人）
state: 用户状态（启用、停用）

## 申请人/applicant

(applicant_id, user_id, name, gender, phone, applicant_email, cv, created_at)

applicant_id: 申请人编号，唯一标识
user_id: 对应用户编号，关联 user，可为空；申请人未开通登录账号时为空
name: 申请人姓名
gender: 性别，可为空
phone: 联系电话
applicant_email: 申请人联系邮箱
cv: 简历文件路径或文件地址，可为空
created_at: 创建时间

## 职位/job

(job_id, name, department, description, state)

job_id: 职位编号，唯一标识
name: 职位名称
department: 所属部门，可为空
description: 职位说明，可为空
state: 职位状态（招聘中、已暂停、已关闭）

## 投递/application

(application_id, applicant_id, job_id, state, applied_at, remark)

application_id: 投递编号，唯一标识
applicant_id: 申请人编号，关联 applicant
job_id: 职位编号，关联 job
state: 当前招聘状态（已投递、筛选中、待面试、面试中、已录用、已淘汰）
applied_at: 投递时间
remark: 招聘备注，可为空

说明：申请人的招聘状态放在 application 中，因为同一申请人可以投递多个职位，每次投递的状态可能不同。

## 面试官/interviewer

(interviewer_id, user_id, name, department)

interviewer_id: 面试官编号，唯一标识
user_id: 对应用户编号，关联 user
name: 面试官姓名
department: 所属部门，可为空

## 面试/interview

(interview_id, start_time, end_time, location, state, result, remark)

interview_id: 面试编号，唯一标识
start_time: 面试开始时间
end_time: 面试结束时间
location: 面试地点或线上会议地址，可为空
state: 面试状态（待确认、已确认、进行中、已结束、已取消）
result: 面试结果（待定、通过、不通过），未结束时为空
remark: 面试备注，可为空

## 面试官关联/interview_interviewer

(interview_id, interviewer_id)

interview_id: 面试编号，关联 interview
interviewer_id: 面试官编号，关联 interviewer

说明：一场面试可以关联一名或多名面试官。关联一名面试官时为单人面试，关联多名面试官时为多人面试。

## 面试官职位分配/interviewer_job_assignment

(assignment_id, interviewer_id, job_id, source, state, requested_at, confirmed_at)

assignment_id: 分配编号，唯一标识
interviewer_id: 面试官编号，关联 interviewer
job_id: 职位编号，关联 job
source: 发起方式（面试官申请、管理员邀请）
state: 分配状态（待面试官确认、已生效、已拒绝、已撤销）
requested_at: 申请或邀请发起时间
confirmed_at: 面试官确认时间，可为空

说明：管理员不能直接生效分配。面试官主动申请，或管理员发起邀请后，都必须由面试官确认，状态变为“已生效”后才能查看和筛选该职位的候选人。

## 面试申请人关联/interview_applicant

(interview_id, application_id)

interview_id: 面试编号，关联 interview
application_id: 投递编号，关联 application

说明：一场面试可以关联一名或多名申请人。关联一名申请人时为单人申请人面试，关联多名申请人时为多人申请人面试。

## 通知/notification

(notification_id, user_id, application_id, interview_id, content, state, created_at)

notification_id: 通知编号，唯一标识
user_id: 接收用户编号，关联 user
application_id: 相关投递编号，可为空
interview_id: 相关面试编号，可为空
content: 通知内容
state: 通知状态（未读、已读）
created_at: 通知创建时间

## 关系说明

- 一个申请人可以投递多个职位。
- 一个职位可以收到多个申请人的投递。
- 一条投递记录只对应一个申请人和一个职位。
- 一条投递记录可以对应多次面试。
- 一场面试至少关联一名面试官，也可以关联多名面试官。
- 一场面试关联一名面试官时为单人面试，关联多名面试官时为多人面试。
- 一场面试至少关联一名申请人，也可以关联多名申请人。
- 一场面试关联一名申请人时为单人申请人面试，关联多名申请人时为多人申请人面试。
- 一个用户可以对应一个面试官账号。
- 一名面试官可以申请或确认负责多个职位；一个职位也可以由多名面试官共同负责。
- 一个用户最多对应一个申请人账号；申请人可以暂时没有登录账号。
- 管理员和招聘人员只绑定 user，不绑定 applicant 或 interviewer。
- 一条投递记录或面试可以产生通知。

## 设计约定

- 所有对象都使用唯一编号作为主键。
- `application_id`、`applicant_id`、`job_id`、`interviewer_id` 和 `user_id` 使用外键关联。
- `applicant.user_id` 可为空且唯一；`interviewer.user_id` 必填且唯一，确保一个账号最多绑定一个业务个体。
- 管理员和招聘人员通过 `user.role` 识别，不需要建立额外的业务个体表。
- 账号角色与绑定对象类型必须一致：`applicant` 绑定申请人角色，`interviewer` 绑定面试官角色；管理员和招聘人员不得绑定这两类对象。
- `interview_interviewer` 使用 `(interview_id, interviewer_id)` 作为联合唯一键，避免同一面试重复关联同一名面试官。
- `interview_applicant` 使用 `(interview_id, application_id)` 作为联合唯一键，避免同一申请人在同一面试中重复关联。
- `interviewer_job_assignment` 使用 `(interviewer_id, job_id)` 作为联合唯一键；只有 `state` 为“已生效”的分配允许面试官访问该职位的候选人与面试任务。
- 状态字段使用字符串加约束，避免直接使用 PostgreSQL 专属 ENUM，便于兼容 Microsoft SQL Server。
- 时间统一保存为 UTC 时间，页面显示时再转换为本地时间。
- 简历暂时只保存文件路径，不在数据库中保存文件正文。
- 暂不单独保存状态历史、面试评价、操作日志和 AI 分析明细，等确有需求后再增加。
