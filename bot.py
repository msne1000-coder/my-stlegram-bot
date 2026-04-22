from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, filters, ContextTypes
from datetime import datetime
from pymongo import MongoClient
import asyncio
import certifi

# --- 설정 구간 ---
TOKEN = '8715567956:AAFET_9378_Sj9S6KoDQ4f__Ci3TYZZKdlw'
# 아래 주소에 본인의 아이디:비밀번호를 꼭 넣으세요!
MONGO_URL = 'mongodb+srv://msne123123:<db_password>@cluster0.txj9mmd.mongodb.net/?appName=Cluster0'

# MongoDB 연결 설정
client = MongoClient(MONGO_URL, tlsCAFile=certifi.where())
db = client['telegram_bot']
collection = db['alarms']

# 데이터 불러오기 (DB 버전)
def load_data():
    return list(collection.find({}, {'_id': 0}))

# 데이터 저장하기 (DB 버전)
def save_alarm(alarm_doc):
    collection.insert_one(alarm_doc)

# 알림 체크 및 삭제
async def check_alarm(app):
    while True:
        now = datetime.now().strftime("%H:%M")
        # 현재 시간과 일치하는 알림 찾기
        alarms = list(collection.find({"time": now}))
        
        for item in alarms:
            try:
                await app.bot.send_message(chat_id=item["chat_id"], text=f"⏰ 알림!\n{item['text']}")
                # 메시지 전송 후 DB에서 삭제
                collection.delete_one({"_id": item["_id"]})
            except Exception as e:
                print(f"전송 실패: {e}")

        await asyncio.sleep(60)

# 메시지 처리 로직
async def reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    msg = update.message.text
    
    if msg.startswith("추가"):
        try:
            text_time = msg.replace("추가", "").strip()
            text, time = text_time.rsplit(" ", 1)

            alarm_doc = {
                "text": text,
                "time": time,
                "chat_id": update.message.chat_id
            }
            save_alarm(alarm_doc)
            await update.message.reply_text(f"✅ DB 저장 완료!\n→ {text} ({time})")
        except:
            await update.message.reply_text("형식: 추가 공부 18:30")

    elif msg == "목록":
        data = load_data()
        if not data:
            await update.message.reply_text("알림 없음 😢")
        else:
            res = "\n".join([f"{i+1}. {d['text']} ({d['time']})" for i, d in enumerate(data)])
            await update.message.reply_text(f"⏰ 현재 알림 목록\n{res}")
    else:
        await update.message.reply_text("사용법: '추가 할일 00:00' 또는 '목록'")

# 실행부
if __name__ == '__main__':
    app = ApplicationBuilder().token(TOKEN).build()
    
    # 텍스트 메시지 핸들러 (개인/그룹 모두 허용)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, reply))

    # 알림 루프 실행
    app.job_queue.run_once(lambda ctx: asyncio.create_task(check_alarm(app)), 0)

    print("DB 연동 알림 봇 실행 중...")
    app.run_polling()