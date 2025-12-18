"""
database.py - SQLite 데이터베이스 관리 모듈

Repository 패턴을 적용하여 데이터 접근 로직을 캡슐화
"""

import sqlite3
from datetime import datetime, date
from typing import Optional
from dataclasses import dataclass
from contextlib import contextmanager

# 데이터베이스 파일 경로
DB_PATH = "expense_tracker.db"


@dataclass
class Expense:
    """지출 항목 데이터 클래스"""
    id: Optional[int]
    category: str
    amount: int
    description: str
    date: date
    created_at: Optional[datetime] = None
    
    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'category': self.category,
            'amount': self.amount,
            'description': self.description,
            'date': self.date.isoformat() if isinstance(self.date, date) else self.date,
            'created_at': self.created_at
        }


@dataclass
class Budget:
    """예산 데이터 클래스"""
    id: Optional[int]
    year_month: str  # "2024-11" 형식
    amount: int
    created_at: Optional[datetime] = None


class DatabaseManager:
    """데이터베이스 연결 관리"""
    
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self._init_database()
    
    @contextmanager
    def get_connection(self):
        """컨텍스트 매니저로 DB 연결 관리"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # 딕셔너리처럼 접근 가능
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def _init_database(self):
        """테이블 초기화"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # 지출 테이블
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS expenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    amount INTEGER NOT NULL,
                    description TEXT,
                    date DATE NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 예산 테이블
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS budgets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    year_month TEXT UNIQUE NOT NULL,
                    amount INTEGER NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 카테고리 테이블 (확장성을 위해)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    icon TEXT,
                    color TEXT
                )
            """)
            
            # 기본 카테고리 삽입
            default_categories = [
                ('식비', '🍚', '#FF6B6B'),
                ('교통', '🚌', '#4ECDC4'),
                ('카페', '☕', '#95E1D3'),
                ('쇼핑', '🛒', '#F38181'),
                ('문화', '🎬', '#AA96DA'),
                ('의료', '💊', '#FCBAD3'),
                ('통신', '📱', '#A8D8EA'),
                ('기타', '📌', '#C4C4C4')
            ]
            
            cursor.executemany("""
                INSERT OR IGNORE INTO categories (name, icon, color) VALUES (?, ?, ?)
            """, default_categories)


class ExpenseRepository:
    """지출 데이터 Repository - CRUD 담당"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    def create(self, expense: Expense) -> int:
        """지출 등록"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO expenses (category, amount, description, date)
                VALUES (?, ?, ?, ?)
            """, (expense.category, expense.amount, expense.description, expense.date))
            return cursor.lastrowid
    
    def get_by_id(self, expense_id: int) -> Optional[Expense]:
        """ID로 지출 조회"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,))
            row = cursor.fetchone()
            if row:
                return self._row_to_expense(row)
            return None
    
    def get_all(self, limit: int = 100) -> list[Expense]:
        """전체 지출 조회 (최신순)"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM expenses ORDER BY date DESC, id DESC LIMIT ?
            """, (limit,))
            return [self._row_to_expense(row) for row in cursor.fetchall()]
    
    def get_by_date_range(self, start_date: date, end_date: date) -> list[Expense]:
        """기간별 지출 조회"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM expenses 
                WHERE date BETWEEN ? AND ?
                ORDER BY date DESC, id DESC
            """, (start_date, end_date))
            return [self._row_to_expense(row) for row in cursor.fetchall()]
    
    def get_by_month(self, year: int, month: int) -> list[Expense]:
        """월별 지출 조회"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM expenses 
                WHERE strftime('%Y', date) = ? AND strftime('%m', date) = ?
                ORDER BY date DESC, id DESC
            """, (str(year), f"{month:02d}"))
            return [self._row_to_expense(row) for row in cursor.fetchall()]
    
    def update(self, expense: Expense) -> bool:
        """지출 수정"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE expenses 
                SET category = ?, amount = ?, description = ?, date = ?
                WHERE id = ?
            """, (expense.category, expense.amount, expense.description, 
                  expense.date, expense.id))
            return cursor.rowcount > 0
    
    def delete(self, expense_id: int) -> bool:
        """지출 삭제"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
            return cursor.rowcount > 0
    
    def _row_to_expense(self, row: sqlite3.Row) -> Expense:
        """DB Row를 Expense 객체로 변환"""
        return Expense(
            id=row['id'],
            category=row['category'],
            amount=row['amount'],
            description=row['description'],
            date=datetime.strptime(row['date'], '%Y-%m-%d').date() if isinstance(row['date'], str) else row['date'],
            created_at=row['created_at']
        )


class BudgetRepository:
    """예산 데이터 Repository"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    def set_budget(self, year_month: str, amount: int) -> int:
        """예산 설정 (없으면 생성, 있으면 업데이트)"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO budgets (year_month, amount) VALUES (?, ?)
                ON CONFLICT(year_month) DO UPDATE SET amount = ?
            """, (year_month, amount, amount))
            return cursor.lastrowid
    
    def get_budget(self, year_month: str) -> Optional[int]:
        """특정 월 예산 조회"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT amount FROM budgets WHERE year_month = ?
            """, (year_month,))
            row = cursor.fetchone()
            return row['amount'] if row else None
    
    def get_all_budgets(self) -> list[Budget]:
        """전체 예산 조회"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM budgets ORDER BY year_month DESC")
            return [
                Budget(
                    id=row['id'],
                    year_month=row['year_month'],
                    amount=row['amount'],
                    created_at=row['created_at']
                )
                for row in cursor.fetchall()
            ]


class CategoryRepository:
    """카테고리 Repository"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    def get_all(self) -> list[dict]:
        """전체 카테고리 조회"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM categories ORDER BY id")
            return [dict(row) for row in cursor.fetchall()]
    
    def add_category(self, name: str, icon: str = '📌', color: str = '#C4C4C4') -> int:
        """카테고리 추가"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR IGNORE INTO categories (name, icon, color) VALUES (?, ?, ?)
            """, (name, icon, color))
            return cursor.lastrowid


# 편의를 위한 팩토리 함수
def get_repositories():
    """Repository 인스턴스들을 반환"""
    db_manager = DatabaseManager()
    return {
        'expense': ExpenseRepository(db_manager),
        'budget': BudgetRepository(db_manager),
        'category': CategoryRepository(db_manager)
    }
