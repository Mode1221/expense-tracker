"""
sample_data.py - 테스트용 샘플 데이터 생성

프로젝트 테스트 및 시연을 위한 더미 데이터 생성 스크립트
"""

import random
from datetime import date, timedelta
from database import get_repositories, Expense

def generate_sample_data():
    """샘플 데이터 생성"""
    repos = get_repositories()
    
    # 카테고리별 지출 범위 설정
    category_ranges = {
        '식비': (5000, 15000),
        '교통': (1400, 3000),
        '카페': (3500, 7000),
        '쇼핑': (10000, 50000),
        '문화': (10000, 20000),
        '기타': (2000, 10000)
    }
    
    # 설명 템플릿
    descriptions = {
        '식비': ['점심 식사', '저녁 식사', '배달 음식', '편의점', '야식'],
        '교통': ['지하철', '버스', '택시', 'KTX', '고속버스'],
        '카페': ['아메리카노', '카페라떼', '디저트', '스터디카페', '빵'],
        '쇼핑': ['옷', '신발', '생활용품', '문구', '전자제품'],
        '문화': ['영화', '도서', '전시회', 'OTT 구독', '콘서트'],
        '기타': ['병원', '약국', '미용실', '세탁', '기타 지출']
    }
    
    # 최근 3개월 데이터 생성
    today = date.today()
    start_date = today - timedelta(days=90)
    
    print("📊 샘플 데이터 생성 중...")
    
    expenses_created = 0
    current_date = start_date
    
    while current_date <= today:
        # 하루에 1~5개의 지출 생성 (랜덤)
        daily_expenses = random.randint(1, 5)
        
        for _ in range(daily_expenses):
            category = random.choice(list(category_ranges.keys()))
            min_amount, max_amount = category_ranges[category]
            
            # 100원 단위로 반올림
            amount = round(random.randint(min_amount, max_amount) / 100) * 100
            description = random.choice(descriptions[category])
            
            expense = Expense(
                id=None,
                category=category,
                amount=amount,
                description=description,
                date=current_date
            )
            
            repos['expense'].create(expense)
            expenses_created += 1
        
        current_date += timedelta(days=1)
    
    print(f"✅ 총 {expenses_created}개의 지출 데이터가 생성되었습니다!")
    
    # 예산 설정 (최근 3개월)
    print("\n💰 예산 설정 중...")
    
    for i in range(3):
        target_date = today - timedelta(days=30 * i)
        year_month = f"{target_date.year}-{target_date.month:02d}"
        budget_amount = random.choice([400000, 500000, 600000])
        
        repos['budget'].set_budget(year_month, budget_amount)
        print(f"  {year_month}: {budget_amount:,}원")
    
    print("\n🎉 샘플 데이터 생성 완료!")
    print("   'streamlit run app.py' 명령어로 앱을 실행하세요.")


if __name__ == "__main__":
    generate_sample_data()
