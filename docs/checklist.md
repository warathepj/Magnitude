## Dev Checklist: รัน Magnitude บน Ubuntu (4 คอร์ / แรม 16 GB / ไม่มี GPU)

### 0) ตั้งเป้าให้ตรงกับเครื่องก่อน
- [x] **ใช้โมเดล Qwen3.5 9B (Q4):** โมเดลหลักที่แนะนำสำหรับสเปกนี้ (ไฟล์ GGUF Q4 ~6 GB จุในแรม 16 GB ได้สบาย) ส่วนโมเดล 35B โหลดไม่ผ่านบนสเปกนี้ ตรงกับในวิดีโอ
- [x] **ตั้งความคาดหวังเรื่องความเร็ว:** บน CPU ล้วนน่าจะได้ราว 8–15 โทเคน/วินาทีกับโมเดลเล็ก ส่วนตัวเลข 31–79 โทเคน/วินาทีที่ผู้พัฒนาอ้างนั้นวัดบนเครื่องที่มี GPU
- [x] **เข้าใจข้อจำกัด:** ตัวช่วยเรื่อง SSD ได้ผลดีกับโมเดลแบบ MoE เท่านั้น และหน่วยความจำที่เร็วที่สุดต้องจุ "active experts" ได้ ([github](https://github.com/magnitudedev/magnitude)) บนเครื่องนี้หน่วยความจำนั้นก็คือ RAM

### 1) ตรวจเครื่องก่อนติดตั้ง
- [ ] `lsb_release -a` เพื่อเช็กว่าเป็น Ubuntu 22.04/24.04 ขึ้นไป
- [ ] `nproc && free -h` ดูจำนวนคอร์และแรม**ว่าง**จริง ควรปิดโปรแกรมที่กินแรมก่อน
- [ ] `grep -o -m1 avx2 /proc/cpuinfo` ถ้ามี AVX2 จะช่วยให้ CPU inference เร็วขึ้น
- [ ] `lsblk -d -o name,rota,tran,size` เช็กว่าเป็น NVMe (`tran=nvme`, `rota=0`) ถ้าเป็น HDD ไม่ควรให้โมเดลล้นไปที่ดิสก์
- [ ] `df -h ~` ควรมีที่ว่างอย่างน้อย ~10 GB สำหรับเก็บโมเดล GGUF (Qwen3.5 9B Q4 ~6 GB + binary + data) — พื้นที่มี 13 GB ใช้ได้แบบพอดี แต่อย่าโหลดโมเดลที่สอง

### 2) ติดตั้ง
**ทางที่เลือก: Native CLI (เบากว่า ประหยัดพื้นที่ เหมาะกับเครื่องที่มีพื้นที่จำกัด)**
- [ ] `curl -fsSL https://magnitude.dev/install.sh | sh` ([github](https://github.com/magnitudedev/magnitude))

<details>
<summary>ทางทางเลือก: Docker (เหมือนในวิดีโอ — กินพื้นที่มากกว่า เหมาะกับเครื่องที่มีพื้นที่เหลือเยอะ)</summary>

- [ ] ติดตั้ง Docker Engine แล้วรัน `sudo usermod -aG docker $USER` จากนั้น logout แล้ว login ใหม่
- [ ] รัน container โดย**ต้องมี volume** ไม่อย่างนั้นโมเดลและคีย์จะหายเมื่อลบ container:
```bash
docker run -d --name magnitude --restart unless-stopped \
  -p 10100:10100 -v magnitude:/data \
  magnitudedev/magnitude
```
- [ ] image ตัวเดียวรองรับทั้ง CPU, CUDA และ Vulkan ([computingforgeeks](https://computingforgeeks.com/magnitude-inference-engine-install/)) และเครื่องที่ไม่มี GPU **ไม่ต้องใส่** ส่วน `deploy: nvidia`
- [ ] ถ้าอยากใช้ Compose ให้ตั้ง `MAGNITUDE_NETWORK_KEY` ผ่านไฟล์ `.env` ([magnitude](https://docs.magnitude.dev/installation/docker))
- [ ] ดูคีย์ได้จาก `docker logs magnitude` เพราะพอร์ตที่ publish จาก Docker **บังคับใช้คีย์เสมอ** ([devhints](https://devhints.io/magnitude))

</details>

### 3) ให้ระบบประเมินเครื่องและเลือกโมเดล
- [ ] เปิด `http://localhost:10100` (Native CLI รันในเครื่อง ไม่ต้องใส่คีย์ เว้นแต่เปิดออกเครือข่าย)
- [ ] **รอให้ profiling เสร็จก่อน** แล้วเลือก **Qwen3.5 9B (Q4)** ตามที่ตั้งเป้าไว้ในข้อ 0
- [ ] ดู quant และขนาดไฟล์ก่อนโหลด เช่น `magnitude models show <model-id>` ([computingforgeeks](https://computingforgeeks.com/magnitude-inference-engine-install/))
- [ ] กฎง่าย ๆ คือขนาดไฟล์โมเดลไม่ควรเกินราว 60% ของแรมว่าง (เผื่อ OS และ context)

### 4) ทดสอบ API
- [ ] ทดสอบ endpoint แบบ OpenAI ที่ `http://localhost:10100/inference/v1` ([magnitude](https://docs.magnitude.dev/installation/docker))
```bash
export MAG_KEY=xxxx
curl http://localhost:10100/inference/v1/chat/completions \
  -H "Authorization: Bearer $MAG_KEY" -H "Content-Type: application/json" \
  -d '{"model":"qwen3.5-9b-q4","messages":[{"role":"user","content":"hello"}]}'
```
- [ ] ทดสอบ endpoint แบบ Anthropic ด้วย (ดู path ที่แน่นอนใน docs)
- [ ] จดผล tok/s, เวลาจนได้โทเคนแรก และค่า RAM สูงสุดจาก `htop` เก็บไว้เป็น baseline

### 5) เชื่อมต่อเอเจนต์เขียนโค้ด
- [ ] ใช้คำสั่ง `magnitude connections connect claude-code` หรือ `... connect codex` ([computingforgeeks](https://computingforgeeks.com/magnitude-inference-engine-install/)) หรือกดปุ่ม Connect ใน UI
- [ ] Native CLI: base URL คือ `http://localhost:10100/inference/v1` ไม่ต้องมี API key (บนเครื่องตัวเอง)
- [ ] ระวังเรื่องนี้: เอเจนต์จะส่ง context ยาวมาก บน CPU จึงอาจช้ามาก ควรเริ่มจากงานเล็ก ๆ และลด context window

### 6) ความปลอดภัยและการดูแลระบบ
- [ ] ถ้าไม่ได้ใช้จากเครื่องอื่น ให้ bind เฉพาะ localhost (Native CLI รันในเครื่องอยู่แล้ว — ไม่ต้องตั้งค่าเพิ่ม)
- [ ] ถ้าเปิดออกเครือข่าย ให้ใช้ `ufw` จำกัด IP ที่เข้าถึงได้ และอย่า commit คีย์ลง git
- [ ] วิธีอัปเกรด (Native CLI): รัน install script ซ้ำ โมเดลและข้อมูลยังอยู่ที่เดิม ([magnitude](https://docs.magnitude.dev/installation/docker))
- [ ] ตั้ง swap ไว้ 4–8 GB กันระบบโดน OOM kill (แต่ไม่ได้ช่วยให้เร็วขึ้น)

### 7) ถ้ามีปัญหา
| อาการ | สิ่งที่ควรเช็ก |
|---|---|
| โหลดโมเดลไม่ผ่าน | แรมว่างไม่พอ ให้ลดขนาดโมเดลหรือ quant |
| ช้ามาก | ดิสก์ไม่ใช่ NVMe, ไม่มี AVX2, context ยาวเกินไป |
| โมเดลหายหลังรีสตาร์ต | (Docker) ลืมใส่ `-v magnitude:/data` — Native CLI ไม่เจอปัญหานี้ |
| 401 Unauthorized | (Docker) ลืมใส่คีย์ — Native CLI บน localhost ไม่ต้องใช้คีย์ |

**หมายเหตุ:** Magnitude ยังเป็นโปรเจกต์ใหม่และอัปเดตเร็ว ชื่อโมเดลและคำสั่งย่อยบางตัวอาจเปลี่ยนได้ ควรเช็กกับ [docs](https://docs.magnitude.dev/installation/docker) ก่อนใช้งาน

ถ้าต้องการ สคริปต์ benchmark tok/s หรือแปลง checklist นี้เป็นไฟล์ PDF / Word ก็ได้ครับ
