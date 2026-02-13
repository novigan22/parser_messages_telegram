from sqlalchemy import create_engine, Column, BigInteger, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

Base = declarative_base()


class SentMessage(Base):
    __tablename__ = 'sent_messages'
    
    user_id = Column(BigInteger, primary_key=True)
    sent_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<SentMessage(user_id={self.user_id}, sent_at={self.sent_at})>"


class Database:
    def __init__(self, db_path='telegram_bot.db'):
        self.engine = create_engine(f'sqlite:///{db_path}', echo=False)
        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        self.session = Session()
    
    def is_user_contacted(self, user_id):
        return self.session.query(SentMessage).filter_by(user_id=user_id).first() is not None
    
    def add_contacted_user(self, user_id):
        if not self.is_user_contacted(user_id):
            new_entry = SentMessage(user_id=user_id)
            self.session.add(new_entry)
            self.session.commit()
    
    def get_all_contacted_users(self):
        return [entry.user_id for entry in self.session.query(SentMessage).all()]
    
    def close(self):
        self.session.close()