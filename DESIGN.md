# Design

ทำไม factory ถึงทำงานแบบนี้ วิธีใช้อยู่ใน [`README.md`](README.md)

## หลักสามข้อ

1. **ทุกขั้นทิ้งไฟล์ให้ขั้นถัดไปอ่าน** ไม่มีการตัดสินใจไหนอยู่แค่ในแชต session ตายก็ทำต่อได้ และย้อนดูได้ว่าใครขอ อะไรถูกสร้าง และใครอนุมัติ
2. **Script ตัดสินสิ่งที่ตรวจได้ agent ตัดสินสิ่งที่ต้องใช้วิจารณญาณ** prompt เป็นคำแนะนำที่ได้ผลเกือบทุกครั้ง กฎที่ห้ามพลาดจึงอยู่ใน script หรือ hook
3. **คนอยู่ที่จุดตัดสินใจ** คืออนุมัติแผน งานที่ approver ไม่มั่นใจ และทุกอย่างที่ขึ้น production

## ส่วนประกอบ

| ส่วน | ไฟล์ | หน้าที่ |
|---|---|---|
| Skill | `.claude/skills/factory/` | `SKILL.md` คุมคิว, `milestones.md` วางแผนและปิด, `release.md` ออกของ |
| Agents | `.claude/agents/` | แปดบทบาท แต่ละตัวเขียนไฟล์เดียวและตอบบรรทัดเดียว |
| State | `factory/bin/job` | เป็นตัวเดียวที่เขียน `job.json` และปฏิเสธการข้ามขั้น |
| Gate | `factory/bin/gate`, `factory/checks.sh` | ตัดสินว่า branch ใช้ได้ไหม |
| Routing | `factory/bin/route` | ความเสี่ยง → reviewers และ models |
| Issues | `factory/bin/issues` | task → issue |
| Git flow | `factory/bin/release`, `factory/bin/guard` | release, hotfix และรั้วของ branch ร่วม |

## การตัดสินใจ

**แผนต้อง merge ก่อนมี issue** `factory/bin/issues` อ่าน task จาก `origin/develop` factory จึงไม่มีทางสร้างจากแผนที่คุณยังไม่อนุมัติ

**intent แยกจาก requirement** requirement บอกว่าระบบต้องทำอะไรและถูกแก้ไปเรื่อย ๆ ส่วน intent บอกว่าตอนนั้นทำเพราะอะไรและไม่เปลี่ยนอีก

**การ merge บน GitHub คือการอนุมัติ** ถ้าให้ factory ถามในแชตแล้ว merge เอง การอนุมัติจะขึ้นกับว่า prompt ถูกทำตามไหม และหายไปใน bypass mode `release` จึงไม่มีโค้ดที่ merge เข้า `main` เลย ทำได้แค่ตรวจว่า PR ถูก merge แล้ว

**guard ดูคำสั่ง ไม่ได้ดูเจตนา** มันอ่านคำสั่ง Bash หา `git commit`, `merge`, `push` และ `gh pr merge` ที่กระทบ branch ร่วม script ของ factory เรียก git เองจึงไม่ผ่าน hook คำสั่งที่ซ่อนใน script, alias หรือ `eval` หลุดได้ การบังคับจริงอยู่ที่ GitHub

**`CHANGELOG.md` เขียนตอน release** ถ้าให้แต่ละ job เขียน งานที่ขนานกันจะ conflict ที่บรรทัดเดียวกัน `release` ร่างจากชื่อ PR แล้วให้คนเรียบเรียง

**hotfix ระหว่างที่มี release ค้าง** ทั้งสอง branch แก้ `VERSION` และ `CHANGELOG.md` จึงชนกันเสมอ `release` แก้สองไฟล์นี้เอง (ใช้ version ที่สูงกว่า และเก็บ changelog ทั้งสองส่วน) conflict ในไฟล์อื่นหยุดให้คนดู

**gate ตรวจการติ๊ก `progress.md`** `issues`, `close` และคนใช้ไฟล์นี้ดูว่าอะไรเสร็จ ถ้าลืมติ๊กแล้ว merge ไป เอกสารจะโกหกโดยไม่มีใครรู้

**model ที่ไม่มีราคาแค่เตือน** ฉบับก่อนหยุดทุกคำสั่งเมื่อเจอ model ใหม่ ทั้งที่ค่าใช้จ่ายเป็นแค่ข้อมูลประกอบ ตอนนี้ตัวเลขจะต่ำกว่าจริงจนกว่าจะเติมราคาใน `factory/config.json`

**ไม่มีโหมด trunk** ให้เลือกได้หมายถึงทุกกฎต้องมีสองฉบับ repo นี้เลือก git flow อย่างเดียว

## AI-native SDLC playbook

| Playbook | ใน factory |
|---|---|
| Plan: `intent.md` ที่ product owner อนุมัติ | `docs/intent/M<n>.md` ใน `/factory plan` |
| Design: `spec.md` พร้อมประเด็นที่คนต้องตัดสิน | requirement, design, ADR ตอนวางแผน และ `spec.md` ต่อ job |
| Build: แผนที่คนไม่เคยเห็นบทสนทนาก็ทำตามได้ | หัวข้อ `## Plan` ใน `spec.md` |
| งานขนานกันคนละ worktree | หนึ่ง worktree ต่อ job |
| skill เป็นคำแนะนำ hook บังคับ | `guard`, `gate`, `protected_paths` |
| Test: คำสั่งเดียวที่ fail ชัด, test ที่ fail ก่อนแก้ bug | `factory/checks.sh`, กฎของ builder และ hotfix |
| Deploy: agent ที่เขียนโค้ดอนุมัติงานตัวเองไม่ได้ | reviewers กับ approver แยก context |
| Deploy: agent ไปได้ถึงประตู production แต่ผ่านไม่ได้ | คน merge PR ของ release เท่านั้น |
| Maintain: ปิดวงกลับมาที่ intent | `close` เก็บบทเรียนลง docs, `CLAUDE.md` หรือ `checks.sh` |
| วัด first-pass merge และจำนวนรอบ | `job summary`, dashboard, รายงานตอน `close` |

ยังไม่ทำ:

- **deploy และ monitoring**: ต่างกันทุกโปรเจกต์ และ factory ไม่ควรถือสิทธิ์ production
- **managed settings**: เป็นการตัดสินใจระดับองค์กร
- **evals ของ prompts ใน CI**: ควรทำเมื่อมี job จริงพอจะเอามา replay และต้องมีงบ API

## ที่มาของโค้ด

GPLv3 กำหนดให้บอกว่าแก้อะไร repo นี้ดัดแปลงในเดือนธันวาคม 2026 จาก `software-factory-rails` commit `68709b9` ซึ่งดัดแปลงจาก Software Factory for Claude Code (v2) ของ [ZazenCodes](https://zazencodes.com/)

| ไฟล์ | สถานะ |
|---|---|
| `factory/bin/route`, `factory/dashboard.html` | เหมือนของ ZazenCodes |
| `factory/bin/issues` | เหมือนฉบับ Rails |
| `factory/bin/job` | เตือนแทนหยุดเมื่อไม่รู้ราคา model กรอง label ของคิวเองในเครื่อง และส่งงานที่ conflict ตอน merge กลับไปหา builder |
| `factory/bin/gate` | ตรวจ `docs/progress.md` เพิ่มจากฉบับ Rails |
| `factory/config.json`, `factory/checks.sh`, `.claude/settings.json` | ถอดส่วน Rails, เพิ่ม production branch, ราคา และ hook |
| `.claude/agents/`, `templates/docs/` | ถอดส่วน Rails, เพิ่ม `intent/` |
| `.claude/skills/factory/SKILL.md` | เพิ่มคำสั่งใหม่ |
| `factory/bin/release`, `factory/bin/guard`, `factory/NOTICE.md`, `milestones.md`, `release.md` | ใหม่ |
| `README.md`, `DESIGN.md`, `INSTALL.md` | เขียนใหม่ |
