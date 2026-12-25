# Software Factory for Claude Code: design

สถานะ: อนุมัติแนวทาง A และดีไซน์ในแชตเมื่อ 2026-12-25

## เป้าหมาย

factory ของเราเองที่ติดตั้งในโปรเจกต์ stack ไหนก็ได้ คนวางแผนใน `docs/`, agents สร้างงานตามแผนเป็น PR และทุกอย่างเดินตาม git flow โดยคนอนุมัติทุกอย่างที่ขึ้น production branch

แหล่งที่ใช้:
- `software-factory-claude-code-v2` ของ ZazenCodes: queue, state machine, gate, reviewers, dashboard
- `phuwanart/software-factory-rails` commit `68709b9`: ฐานของโค้ด, ระบบ docs, `factory/bin/issues`
- AI-native SDLC playbook: ทุกขั้นทิ้ง artifact, skill เป็นคำแนะนำแต่ hook บังคับได้, คนตัดสินที่ gate

## Approaches

| | ข้อดี | ข้อเสีย |
|---|---|---|
| **A. ต่อยอดจากฉบับ Rails (เลือก)** | ได้ของที่ใช้จริงกับ `resource-planning-project` และ `taskido` แล้ว | ต้องถอด Rails ออก, ติด GPLv3 |
| B. Claude Code plugin | อัปเดตจากที่เดียว | ปรับ agents ต่อโปรเจกต์ยาก, ติด GPLv3 |
| C. เขียนใหม่ | เลือก license ได้ | งานเยอะสุด, เสียส่วนที่พิสูจน์แล้ว |

## คำสั่ง

```
/factory plan M<n>            สัมภาษณ์ → เอกสารแผน → PR เข้า develop
/factory issues M<n>          หนึ่ง issue ต่อหนึ่ง task
/factory run [<issue>]        สร้างงานในคิว
/factory close M<n>           สรุป learnings, ย้ายเข้า archive → PR เข้า develop
/factory release <x.y.z>      develop → release/* → main + tag → develop
/factory hotfix <x.y.z> ...   main → hotfix/* → main + tag → develop
/factory <anything>           ถาม, ให้ feedback, เปิดงาน
```

`plan`/`close` และ `release`/`hotfix` อยู่ในไฟล์แยกข้าง `SKILL.md` เพื่อให้ session ที่รันคิวไม่ต้องโหลด

## Docs-first

- `docs/` เป็น source of truth โครงเดิมจากฉบับ Rails เพิ่ม `docs/intent/M<n>.md` ตาม `intent.md` ของ playbook: ปัญหา, ผลลัพธ์, ผู้ใช้และระบบที่กระทบ, ข้อจำกัด, คำถามที่ค้าง
- ลำดับ artifact: intent → requirement/design → tasks → issue → `spec.md` → PR พร้อมผล review
- เอกสารแผน (`requirement.md`, `intent/`, `design/`, `adr/`, `tasks/`) อยู่ใน `protected_paths` job ที่ต้องแก้จะหยุดเป็น `STATUS: BLOCKED`
- gate ไม่ให้ผ่านถ้า job ของ `M<n>-T<k>` ไม่ได้ติ๊ก task ใน `docs/progress.md`

## Git flow

- เป็นมาตรฐาน: `develop` เป็น base และ default branch ของ GitHub, `main` มีแต่ release ที่ tag แล้ว โปรเจกต์ที่ใช้ชื่ออื่นตั้ง `production_branch` ได้
- **การอนุมัติขึ้น production คือการที่คน merge PR บน GitHub** `factory/bin/release` เปิด PR และรอ ไม่มีคำสั่งไหนของ factory ที่ merge เข้า `main`
- `finish` ทำงานหลัง PR ถูก merge แล้วเท่านั้น: tag merge commit, นำ `main` กลับเข้า `develop` ผ่าน PR ที่ผ่าน `checks.sh`
- `factory/bin/guard` เป็น `PreToolUse` hook กัน agent สั่ง commit/merge บน, push เข้า `main`/`develop` และสั่ง `gh pr merge` เอง script ของ factory ไม่ผ่าน hook จึงยังทำงานได้
- hook เป็นรั้ว ไม่ใช่ sandbox: คำสั่งที่ซ่อนใน script หรือ `eval` หลุดได้ การบังคับจริงคือ branch protection ของ GitHub ซึ่งตัวติดตั้งเสนอให้เปิดบน `main`
- `CHANGELOG.md` ร่างจากชื่อ PR ตั้งแต่ tag ล่าสุด ไม่ให้แต่ละ job แก้เอง เพราะ job ที่ขนานกันจะ conflict

## ทุก stack

agents และ templates ไม่มีคำเฉพาะ stack ตัวติดตั้งอ่าน CI และ manifest ของโปรเจกต์ แล้วเติม `checks.sh`, `CLAUDE.md`, จุดเสี่ยงของ reviewers และเอกสาร `checks.sh` ที่ยังไม่เติมจะ exit 1

## แก้จากฐานเดิม

- `factory/bin/job` หยุดทำงานเมื่อเจอ model ที่ไม่มีราคา: เปลี่ยนเป็นเตือนและไม่นับค่าใช้จ่ายส่วนนั้น
- เพิ่มราคา Opus 5.6 และ Sonnet 5.6 จาก config ของ `resource-planning-project`

## ข้อจำกัด

- GPLv3 และเครดิต ZazenCodes ต้องคงไว้
- Python 3.10+ standard library, `bash`, `git`, `gh`; ไม่เพิ่ม dependency
- README และ DESIGN เป็นภาษาไทย; INSTALL, skills, agents และ templates เป็นภาษาอังกฤษ

## ไม่ทำ

deploy, monitoring, managed settings, evals ใน CI, GitHub Releases, โหมด trunk

## ให้ผู้สร้างตัดสิน

ถ้อยคำใน agents และเอกสาร ตราบใดที่รูปแบบบรรทัดแรก, ชื่อหัวข้อ และชื่อไฟล์ที่ script กับ dashboard อ่านยังเหมือนเดิม
