"""
analytics.py - 데이터 분석 모듈

pandas를 활용한 지출 데이터 분석 및 통계 계산
"""

import pandas as pd
import numpy as np
from datetime import datetime, date, timedelta
from typing import Optional
from database import Expense, ExpenseRepository, BudgetRepository


class ExpenseAnalytics:
    """지출 데이터 분석 클래스"""
    
    def __init__(self, expense_repo: ExpenseRepository, budget_repo: BudgetRepository):
        self.expense_repo = expense_repo
        self.budget_repo = budget_repo
    
    def expenses_to_dataframe(self, expenses: list[Expense]) -> pd.DataFrame:
        """Expense 리스트를 DataFrame으로 변환"""
        if not expenses:
            return pd.DataFrame(columns=['id', 'category', 'amount', 'description', 'date'])
        
        data = [e.to_dict() for e in expenses]
        df = pd.DataFrame(data)
        df['date'] = pd.to_datetime(df['date'])
        return df
    
    def get_monthly_summary(self, year: int, month: int) -> dict:
        """월간 요약 통계"""
        expenses = self.expense_repo.get_by_month(year, month)
        df = self.expenses_to_dataframe(expenses)
        
        year_month = f"{year}-{month:02d}"
        budget = self.budget_repo.get_budget(year_month)
        
        if df.empty:
            return {
                'total_spent': 0,
                'budget': budget or 0,
                'remaining': budget or 0,
                'usage_rate': 0.0,
                'transaction_count': 0,
                'average_per_transaction': 0,
                'daily_average': 0,
                'top_category': None,
                'category_breakdown': {}
            }
        
        total_spent = df['amount'].sum()
        
        # 카테고리별 집계
        category_breakdown = df.groupby('category')['amount'].sum().to_dict()
        top_category = df.groupby('category')['amount'].sum().idxmax()
        
        # 일별 평균 (해당 월의 지출이 있는 날 기준)
        days_with_expense = df['date'].dt.date.nunique()
        daily_average = total_spent / days_with_expense if days_with_expense > 0 else 0
        
        return {
            'total_spent': int(total_spent),
            'budget': budget or 0,
            'remaining': (budget or 0) - int(total_spent),
            'usage_rate': (total_spent / budget * 100) if budget else 0,
            'transaction_count': len(df),
            'average_per_transaction': int(total_spent / len(df)) if len(df) > 0 else 0,
            'daily_average': int(daily_average),
            'top_category': top_category,
            'category_breakdown': category_breakdown
        }
    
    def get_daily_trend(self, year: int, month: int) -> pd.DataFrame:
        """일별 지출 추이"""
        expenses = self.expense_repo.get_by_month(year, month)
        df = self.expenses_to_dataframe(expenses)
        
        if df.empty:
            return pd.DataFrame(columns=['date', 'amount'])
        
        daily = df.groupby(df['date'].dt.date)['amount'].sum().reset_index()
        daily.columns = ['date', 'amount']
        daily['date'] = pd.to_datetime(daily['date'])
        
        # 해당 월의 모든 날짜 생성 (빈 날짜도 포함)
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = date(year, month + 1, 1) - timedelta(days=1)
        
        # 오늘 날짜가 해당 월이면 오늘까지만
        today = date.today()
        if today.year == year and today.month == month:
            end_date = today
        
        all_dates = pd.date_range(start=start_date, end=end_date, freq='D')
        full_df = pd.DataFrame({'date': all_dates})
        
        merged = full_df.merge(daily, on='date', how='left').fillna(0)
        merged['amount'] = merged['amount'].astype(int)
        
        # 누적 합계 추가
        merged['cumulative'] = merged['amount'].cumsum()
        
        return merged
    
    def get_category_breakdown(self, year: int, month: int) -> pd.DataFrame:
        """카테고리별 지출 비율"""
        expenses = self.expense_repo.get_by_month(year, month)
        df = self.expenses_to_dataframe(expenses)
        
        if df.empty:
            return pd.DataFrame(columns=['category', 'amount', 'percentage', 'count'])
        
        category_stats = df.groupby('category').agg({
            'amount': 'sum',
            'id': 'count'
        }).reset_index()
        
        category_stats.columns = ['category', 'amount', 'count']
        total = category_stats['amount'].sum()
        category_stats['percentage'] = (category_stats['amount'] / total * 100).round(1)
        category_stats = category_stats.sort_values('amount', ascending=False)
        
        return category_stats
    
    def get_weekday_pattern(self, year: int, month: int) -> pd.DataFrame:
        """요일별 지출 패턴"""
        expenses = self.expense_repo.get_by_month(year, month)
        df = self.expenses_to_dataframe(expenses)
        
        if df.empty:
            weekdays = ['월', '화', '수', '목', '금', '토', '일']
            return pd.DataFrame({
                'weekday': weekdays,
                'weekday_num': range(7),
                'total': [0] * 7,
                'average': [0] * 7,
                'count': [0] * 7
            })
        
        df['weekday'] = df['date'].dt.dayofweek
        df['weekday_name'] = df['date'].dt.dayofweek.map({
            0: '월', 1: '화', 2: '수', 3: '목', 4: '금', 5: '토', 6: '일'
        })
        
        weekday_stats = df.groupby(['weekday', 'weekday_name']).agg({
            'amount': ['sum', 'mean', 'count']
        }).reset_index()
        
        weekday_stats.columns = ['weekday_num', 'weekday', 'total', 'average', 'count']
        weekday_stats = weekday_stats.sort_values('weekday_num')
        weekday_stats['average'] = weekday_stats['average'].round(0).astype(int)
        
        return weekday_stats
    
    def get_monthly_comparison(self, months: int = 6) -> pd.DataFrame:
        """최근 N개월 비교"""
        today = date.today()
        result = []
        
        for i in range(months):
            # i개월 전
            target_date = today - timedelta(days=30 * i)
            year, month = target_date.year, target_date.month
            
            expenses = self.expense_repo.get_by_month(year, month)
            df = self.expenses_to_dataframe(expenses)
            
            total = df['amount'].sum() if not df.empty else 0
            year_month = f"{year}-{month:02d}"
            budget = self.budget_repo.get_budget(year_month) or 0
            
            result.append({
                'year_month': year_month,
                'year': year,
                'month': month,
                'total': int(total),
                'budget': budget,
                'usage_rate': (total / budget * 100) if budget > 0 else 0
            })
        
        return pd.DataFrame(result).sort_values('year_month')
    
    def get_category_trend(self, year: int, month: int) -> pd.DataFrame:
        """카테고리별 일자 추이 (히트맵용)"""
        expenses = self.expense_repo.get_by_month(year, month)
        df = self.expenses_to_dataframe(expenses)
        
        if df.empty:
            return pd.DataFrame()
        
        df['day'] = df['date'].dt.day
        pivot = df.pivot_table(
            values='amount', 
            index='category', 
            columns='day', 
            aggfunc='sum', 
            fill_value=0
        )
        
        return pivot
    
    def predict_month_end(self, year: int, month: int) -> dict:
        """월말 지출 예측"""
        today = date.today()
        
        # 해당 월이 아니면 예측 불가
        if today.year != year or today.month != month:
            return {'can_predict': False}
        
        expenses = self.expense_repo.get_by_month(year, month)
        df = self.expenses_to_dataframe(expenses)
        
        if df.empty:
            return {'can_predict': False}
        
        # 현재까지의 지출
        current_total = df['amount'].sum()
        
        # 이번 달의 총 일수
        if month == 12:
            days_in_month = (date(year + 1, 1, 1) - date(year, month, 1)).days
        else:
            days_in_month = (date(year, month + 1, 1) - date(year, month, 1)).days
        
        # 지난 일수 (오늘 포함)
        days_passed = today.day
        
        # 일평균 지출로 월말 예측
        daily_average = current_total / days_passed
        predicted_total = daily_average * days_in_month
        
        # 예산
        year_month = f"{year}-{month:02d}"
        budget = self.budget_repo.get_budget(year_month) or 0
        
        return {
            'can_predict': True,
            'current_total': int(current_total),
            'days_passed': days_passed,
            'days_remaining': days_in_month - days_passed,
            'daily_average': int(daily_average),
            'predicted_total': int(predicted_total),
            'budget': budget,
            'predicted_over_budget': int(predicted_total - budget) if budget > 0 else 0,
            'recommended_daily': int((budget - current_total) / (days_in_month - days_passed)) if budget > 0 and days_passed < days_in_month else 0
        }
    
    def get_recent_expenses(self, limit: int = 10) -> pd.DataFrame:
        """최근 지출 내역"""
        expenses = self.expense_repo.get_all(limit=limit)
        return self.expenses_to_dataframe(expenses)
