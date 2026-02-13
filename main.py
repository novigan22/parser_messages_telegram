import os
import asyncio
from datetime import datetime, timedelta
from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.tl.types import User
from database import Database

load_dotenv()

API_ID = int(os.getenv('API_ID', 0))
API_HASH = os.getenv('API_HASH')
PHONE = os.getenv('PHONE')
CHAT_LINKS = os.getenv('CHAT_LINKS', '').split(',')
KEYWORDS = os.getenv('KEYWORDS', '').split(',')
EXCEPTION_CHAT = os.getenv('EXCEPTION_CHAT', '')
MESSAGE_TEMPLATE = os.getenv('MESSAGE_TEMPLATE', '')
CHECK_INTERVAL = int(os.getenv('CHECK_INTERVAL', 60)) 

CHAT_LINKS = [link.strip() for link in CHAT_LINKS if link.strip()]
KEYWORDS = [keyword.strip().lower() for keyword in KEYWORDS if keyword.strip()]


class TelegramAutoSender:
    def __init__(self):
        self.client = TelegramClient('session_name', API_ID, API_HASH)
        self.db = Database()
        self.exception_users = set()
    
    async def get_exception_chat_users(self):
        if not EXCEPTION_CHAT:
            return
        
        try:
            exception_chat = await self.client.get_entity(EXCEPTION_CHAT)
            async for participant in self.client.iter_participants(exception_chat):
                if isinstance(participant, User) and not participant.bot:
                    self.exception_users.add(participant.id)
            print(f"✓ Загружено {len(self.exception_users)} пользователей из чата-исключения")
        except Exception as e:
            print(f"✗ Ошибка при получении чата-исключения: {e}")
    
    async def check_and_send_message(self, chat_link):
        try:
            chat = await self.client.get_entity(chat_link)
            
            messages = await self.client.get_messages(chat, limit=1)
            
            if not messages:
                return
            
            last_message = messages[0]
            
            if not last_message.message:
                return
            
            message_text = last_message.message.lower()
            has_keyword = any(keyword in message_text for keyword in KEYWORDS)
            
            if not has_keyword:
                return
            
            sender = await last_message.get_sender()
            
            if not isinstance(sender, User) or sender.bot:
                return
            
            user_id = sender.id
            
            if self.db.is_user_contacted(user_id):
                return
            
            if user_id in self.exception_users:
                print(f"⊘ Пользователь {user_id} в чате-исключении, пропускаем")
                return
            
            try:
                await self.client.send_message(sender, MESSAGE_TEMPLATE)
                self.db.add_contacted_user(user_id)
                print(f"✓ Сообщение отправлено пользователю {user_id} (@{sender.username or 'без username'})")
            except Exception as e:
                print(f"✗ Ошибка отправки сообщения пользователю {user_id}: {e}")
        
        except Exception as e:
            print(f"✗ Ошибка при обработке чата {chat_link}: {e}")
    
    async def process_all_chats(self):
        print(f"\n🔍 Начинаем проверку {len(CHAT_LINKS)} чатов...")
        print(f"🔑 Ключевые слова: {', '.join(KEYWORDS)}\n")
        
        await self.get_exception_chat_users()
        
        tasks = [self.check_and_send_message(chat_link) for chat_link in CHAT_LINKS]
        await asyncio.gather(*tasks)
        
        print(f"\n✓ Обработка завершена!")
    
    async def run(self):
        await self.client.start(phone=PHONE)
        print("✓ Клиент Telegram запущен")
        print(f"⏰ Интервал проверки: {CHECK_INTERVAL} секунд")
        print("📌 Для остановки нажмите Ctrl+C\n")
        
        cycle_count = 0
        
        while True:
            try:
                cycle_count += 1
                current_time = datetime.now().strftime("%H:%M:%S")
                print(f"{'='*60}")
                print(f"🔄 Цикл #{cycle_count} — Время: {current_time}")
                print(f"{'='*60}")
                
                await self.process_all_chats()
                
                next_check = datetime.now() + timedelta(seconds=CHECK_INTERVAL)
                next_time = next_check.strftime("%H:%M:%S")
                
                print(f"\n💤 Ожидание {CHECK_INTERVAL} секунд...")
                print(f"⏰ Следующая проверка: ~{next_time}\n")
                
                await asyncio.sleep(CHECK_INTERVAL)
                
            except KeyboardInterrupt:
                print("\n\n⚠️ Получен сигнал остановки (Ctrl+C)")
                print("🛑 Завершаю работу...")
                break
                
            except Exception as e:
                print(f"\n❌ Ошибка в цикле: {e}")
                print("🔄 Перезапуск через 10 секунд...")
                await asyncio.sleep(10)
                continue
        
        self.db.close()
        await self.client.disconnect()
        print("✓ Скрипт остановлен")


async def main():
    if not API_ID or API_ID == 0:
        print("✗ Ошибка: API_ID должен быть указан в .env файле (это число без кавычек)")
        print("  Получить можно на https://my.telegram.org/apps")
        return
    
    if not API_HASH:
        print("✗ Ошибка: API_HASH должен быть указан в .env файле (без кавычек)")
        print("  Получить можно на https://my.telegram.org/apps")
        return
    
    if not CHAT_LINKS:
        print("✗ Ошибка: Необходимо указать хотя бы один чат в CHAT_LINKS")
        return
    
    if not KEYWORDS:
        print("✗ Ошибка: Необходимо указать хотя бы одно ключевое слово в KEYWORDS")
        return
    
    if not MESSAGE_TEMPLATE:
        print("✗ Ошибка: Необходимо указать шаблон сообщения в MESSAGE_TEMPLATE")
        return
    
    sender = TelegramAutoSender()
    await sender.run()


if __name__ == '__main__':
    asyncio.run(main())