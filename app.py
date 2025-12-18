"""
app.py - Streamlit 메인 애플리케이션

일일 지출 관리 대시보드
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date, timedelta
from database import get_repositories, Expense, DatabaseManager
from analytics import ExpenseAnalytics

# 페이지 설정
st.set_page_config(
    page_title="💰 지출 관리 대시보드",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 커스텀 CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #4ECDC4;
        text-align: center;
        margin-bottom: 2rem;
    }
    
    /* 메트릭 카드 스타일 - 다크모드 호환 */
    [data-testid="stMetric"] {
        background-color: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.1);
        padding: 1rem;
        border-radius: 10px;
    }
    
    /* 메트릭 라벨 (제목) */
    [data-testid="stMetricLabel"] {
        color: #FFFFFF !important;
    }
    [data-testid="stMetricLabel"] > div {
        color: #FFFFFF !important;
        font-weight: 600 !important;
    }
    [data-testid="stMetricLabel"] p {
        color: #FFFFFF !important;
        font-size: 1rem !important;
    }
    
    /* 메트릭 값 */
    [data-testid="stMetricValue"] {
        color: #4ECDC4 !important;
        font-weight: bold !important;
    }
    [data-testid="stMetricValue"] > div {
        color: #4ECDC4 !important;
    }
    
    /* 메트릭 델타 (변화량) */
    [data-testid="stMetricDelta"] {
        color: #95E1D3 !important;
    }
    
    /* 서브헤더 */
    .stSubheader {
        color: #FFFFFF !important;
    }
</style>
""", unsafe_allow_html=True)


# Repository 초기화 (캐싱)
@st.cache_resource
def init_repositories():
    return get_repositories()


def get_analytics():
    repos = init_repositories()
    return ExpenseAnalytics(repos['expense'], repos['budget'])


def main():
    repos = init_repositories()
    analytics = get_analytics()
    
    # 사이드바
    st.sidebar.markdown("# 💰 지출 관리")
    
    # 현재 날짜 정보
    today = date.today()
    current_year = today.year
    current_month = today.month
    
    # 메뉴 선택
    menu = st.sidebar.radio(
        "메뉴 선택",
        ["📊 대시보드", "➕ 지출 등록", "📋 지출 내역", "📈 분석 리포트", "⚙️ 예산 설정"],
        index=0
    )
    
    # 년월 선택 (사이드바)
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📅 조회 기간")
    
    col1, col2 = st.sidebar.columns(2)
    with col1:
        selected_year = st.selectbox(
            "년도",
            options=list(range(current_year - 2, current_year + 1)),
            index=2
        )
    with col2:
        selected_month = st.selectbox(
            "월",
            options=list(range(1, 13)),
            index=current_month - 1
        )
    
    # 사이드바에 예산 현황 표시
    st.sidebar.markdown("---")
    year_month = f"{selected_year}-{selected_month:02d}"
    budget = repos['budget'].get_budget(year_month)
    summary = analytics.get_monthly_summary(selected_year, selected_month)
    
    st.sidebar.markdown("### 💵 예산 현황")
    if budget:
        st.sidebar.metric("설정 예산", f"{budget:,}원")
        st.sidebar.metric("사용 금액", f"{summary['total_spent']:,}원")
        
        remaining = budget - summary['total_spent']
        delta_color = "normal" if remaining >= 0 else "inverse"
        st.sidebar.metric(
            "잔여 예산", 
            f"{remaining:,}원",
            delta=f"{summary['usage_rate']:.1f}% 사용",
            delta_color=delta_color
        )
        
        # 진행 바
        progress = min(summary['usage_rate'] / 100, 1.0)
        st.sidebar.progress(progress)
    else:
        st.sidebar.warning("예산이 설정되지 않았습니다")
    
    # 메인 컨텐츠
    if menu == "📊 대시보드":
        render_dashboard(analytics, selected_year, selected_month, repos)
    elif menu == "➕ 지출 등록":
        render_add_expense(repos)
    elif menu == "📋 지출 내역":
        render_expense_list(repos, selected_year, selected_month)
    elif menu == "📈 분석 리포트":
        render_analysis(analytics, selected_year, selected_month)
    elif menu == "⚙️ 예산 설정":
        render_budget_settings(repos)


def render_dashboard(analytics: ExpenseAnalytics, year: int, month: int, repos: dict):
    """대시보드 메인 화면"""
    st.markdown('<h1 class="main-header">📊 지출 대시보드</h1>', unsafe_allow_html=True)
    
    summary = analytics.get_monthly_summary(year, month)
    
    # 상단 메트릭 카드
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="💳 총 지출",
            value=f"{summary['total_spent']:,}원",
            delta=f"{summary['transaction_count']}건"
        )
    
    with col2:
        budget = summary['budget']
        if budget > 0:
            st.metric(
                label="📊 예산 대비",
                value=f"{summary['usage_rate']:.1f}%",
                delta=f"잔여 {summary['remaining']:,}원",
                delta_color="normal" if summary['remaining'] >= 0 else "inverse"
            )
        else:
            st.metric(label="📊 예산 대비", value="미설정")
    
    with col3:
        st.metric(
            label="📅 일평균 지출",
            value=f"{summary['daily_average']:,}원"
        )
    
    with col4:
        if summary['top_category']:
            st.metric(
                label="🏆 최다 지출",
                value=summary['top_category']
            )
        else:
            st.metric(label="🏆 최다 지출", value="-")
    
    st.markdown("---")
    
    # 차트 영역
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📈 일별 지출 추이")
        daily_df = analytics.get_daily_trend(year, month)
        
        if not daily_df.empty and daily_df['amount'].sum() > 0:
            fig = go.Figure()
            
            # 일별 지출 막대
            fig.add_trace(go.Bar(
                x=daily_df['date'],
                y=daily_df['amount'],
                name='일별 지출',
                marker_color='#4ECDC4'
            ))
            
            # 누적 지출 라인
            fig.add_trace(go.Scatter(
                x=daily_df['date'],
                y=daily_df['cumulative'],
                name='누적 지출',
                line=dict(color='#FF6B6B', width=2),
                yaxis='y2'
            ))
            
            # 예산 라인 추가
            if summary['budget'] > 0:
                fig.add_hline(
                    y=summary['budget'],
                    line_dash="dash",
                    line_color="red",
                    annotation_text=f"예산: {summary['budget']:,}원",
                    yref='y2'
                )
            
            fig.update_layout(
                yaxis=dict(title='일별 지출 (원)', side='left'),
                yaxis2=dict(title='누적 지출 (원)', side='right', overlaying='y'),
                hovermode='x unified',
                showlegend=True,
                legend=dict(orientation='h', yanchor='bottom', y=1.02),
                height=350
            )
            
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("지출 데이터가 없습니다.")
    
    with col2:
        st.subheader("🥧 카테고리별 비율")
        category_df = analytics.get_category_breakdown(year, month)
        
        if not category_df.empty:
            # 카테고리별 아이콘 매핑
            categories = repos['category'].get_all()
            icon_map = {c['name']: c['icon'] for c in categories}
            color_map = {c['name']: c['color'] for c in categories}
            
            category_df['label'] = category_df['category'].apply(
                lambda x: f"{icon_map.get(x, '📌')} {x}"
            )
            
            fig = px.pie(
                category_df,
                values='amount',
                names='label',
                color='category',
                color_discrete_map=color_map,
                hole=0.4
            )
            
            fig.update_traces(
                textposition='inside',
                textinfo='percent+label',
                hovertemplate='%{label}<br>%{value:,}원<br>%{percent}'
            )
            
            fig.update_layout(
                showlegend=False,
                height=350
            )
            
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("지출 데이터가 없습니다.")
    
    # 하단 영역
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📅 요일별 패턴")
        weekday_df = analytics.get_weekday_pattern(year, month)
        
        if weekday_df['total'].sum() > 0:
            fig = px.bar(
                weekday_df,
                x='weekday',
                y='average',
                color='average',
                color_continuous_scale='Blues',
                labels={'weekday': '요일', 'average': '평균 지출'}
            )
            
            fig.update_layout(
                showlegend=False,
                coloraxis_showscale=False,
                height=300
            )
            
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("지출 데이터가 없습니다.")
    
    with col2:
        st.subheader("🔮 월말 예측")
        prediction = analytics.predict_month_end(year, month)
        
        if prediction.get('can_predict'):
            col_a, col_b = st.columns(2)
            
            with col_a:
                st.metric("현재까지 지출", f"{prediction['current_total']:,}원")
                st.metric("예상 월말 지출", f"{prediction['predicted_total']:,}원")
            
            with col_b:
                st.metric("남은 일수", f"{prediction['days_remaining']}일")
                if prediction['budget'] > 0:
                    if prediction['predicted_over_budget'] > 0:
                        st.metric(
                            "예산 초과 예상",
                            f"{prediction['predicted_over_budget']:,}원",
                            delta="초과 위험",
                            delta_color="inverse"
                        )
                    else:
                        st.metric(
                            "예산 내 유지",
                            f"{-prediction['predicted_over_budget']:,}원 여유",
                            delta="양호",
                            delta_color="normal"
                        )
            
            if prediction['budget'] > 0 and prediction['recommended_daily'] > 0:
                st.info(f"💡 예산 내 유지를 위한 권장 일일 지출: **{prediction['recommended_daily']:,}원**")
        else:
            st.info("현재 월이 아니거나 데이터가 없어 예측할 수 없습니다.")


def render_add_expense(repos: dict):
    """지출 등록 화면"""
    st.markdown('<h1 class="main-header">➕ 지출 등록</h1>', unsafe_allow_html=True)
    
    # 카테고리 목록
    categories = repos['category'].get_all()
    category_names = [c['name'] for c in categories]
    
    # 세션 상태 초기화 (빠른 등록용)
    if 'quick_item' not in st.session_state:
        st.session_state.quick_item = None
    if 'quick_amount' not in st.session_state:
        st.session_state.quick_amount = 0
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        with st.form("expense_form", clear_on_submit=True):
            st.subheader("지출 정보 입력")
            
            # 날짜 선택
            expense_date = st.date_input(
                "날짜",
                value=date.today(),
                max_value=date.today()
            )
            
            # 카테고리 선택 (이모지 제거)
            selected_category = st.selectbox(
                "카테고리",
                options=category_names
            )
            
            # 금액 입력
            amount = st.number_input(
                "금액 (원)",
                min_value=0,
                max_value=10000000,
                step=100,
                value=0
            )
            
            # 설명 입력
            description = st.text_input(
                "설명 (선택)",
                placeholder="예: 스타벅스 아메리카노"
            )
            
            submitted = st.form_submit_button("등록하기", use_container_width=True)
            
            if submitted:
                if amount <= 0:
                    st.error("금액을 입력해주세요.")
                else:
                    expense = Expense(
                        id=None,
                        category=selected_category,
                        amount=amount,
                        description=description,
                        date=expense_date
                    )
                    
                    expense_id = repos['expense'].create(expense)
                    st.success(f"지출이 등록되었습니다! (ID: {expense_id})")
                    st.balloons()
    
    with col2:
        st.subheader("빠른 등록")
        st.caption("자주 쓰는 항목을 빠르게 등록하세요")
        
        quick_items = [
            ("커피", "카페", 4500),
            ("점심", "식비", 9000),
            ("버스", "교통", 1500),
            ("지하철", "교통", 1400),
            ("편의점", "식비", 5000),
        ]
        
        # 빠른 등록 버튼 클릭 시 세션에 저장
        for label, category, default_amount in quick_items:
            if st.button(f"{label}", key=f"quick_{label}", use_container_width=True):
                st.session_state.quick_item = {
                    'label': label,
                    'category': category,
                    'default_amount': default_amount
                }
        
        # 빠른 등록 항목이 선택된 경우 금액 입력 폼 표시
        if st.session_state.quick_item:
            st.markdown("---")
            item = st.session_state.quick_item
            st.markdown(f"**{item['label']}** 등록")
            
            with st.form("quick_expense_form", clear_on_submit=True):
                quick_amount = st.number_input(
                    "금액 (원)",
                    min_value=0,
                    max_value=10000000,
                    step=100,
                    value=item['default_amount'],
                    key="quick_amount_input"
                )
                
                col_a, col_b = st.columns(2)
                with col_a:
                    quick_submitted = st.form_submit_button("등록", use_container_width=True)
                with col_b:
                    cancel = st.form_submit_button("취소", use_container_width=True)
                
                if quick_submitted:
                    if quick_amount <= 0:
                        st.error("금액을 입력해주세요.")
                    else:
                        expense = Expense(
                            id=None,
                            category=item['category'],
                            amount=quick_amount,
                            description=item['label'],
                            date=date.today()
                        )
                        repos['expense'].create(expense)
                        st.success(f"{item['label']} {quick_amount:,}원 등록 완료!")
                        st.session_state.quick_item = None
                        st.rerun()
                
                if cancel:
                    st.session_state.quick_item = None
                    st.rerun()


def render_expense_list(repos: dict, year: int, month: int):
    """지출 내역 화면"""
    st.markdown('<h1 class="main-header">📋 지출 내역</h1>', unsafe_allow_html=True)
    
    expenses = repos['expense'].get_by_month(year, month)
    
    if not expenses:
        st.info(f"{year}년 {month}월 지출 내역이 없습니다.")
        return
    
    # 필터 옵션
    col1, col2, col3 = st.columns(3)
    
    categories = repos['category'].get_all()
    category_names = ['전체'] + [c['name'] for c in categories]
    
    with col1:
        filter_category = st.selectbox("카테고리 필터", category_names)
    
    with col2:
        sort_option = st.selectbox("정렬", ["날짜 (최신순)", "날짜 (오래된순)", "금액 (높은순)", "금액 (낮은순)"])
    
    with col3:
        search_query = st.text_input("검색", placeholder="설명으로 검색")
    
    # 필터링
    filtered_expenses = expenses
    
    if filter_category != '전체':
        filtered_expenses = [e for e in filtered_expenses if e.category == filter_category]
    
    if search_query:
        filtered_expenses = [e for e in filtered_expenses if search_query.lower() in (e.description or '').lower()]
    
    # 정렬
    if "날짜 (오래된순)" in sort_option:
        filtered_expenses = sorted(filtered_expenses, key=lambda x: x.date)
    elif "금액 (높은순)" in sort_option:
        filtered_expenses = sorted(filtered_expenses, key=lambda x: x.amount, reverse=True)
    elif "금액 (낮은순)" in sort_option:
        filtered_expenses = sorted(filtered_expenses, key=lambda x: x.amount)
    
    st.markdown(f"**총 {len(filtered_expenses)}건** | 합계: **{sum(e.amount for e in filtered_expenses):,}원**")
    st.markdown("---")
    
    # 카테고리 아이콘 매핑
    icon_map = {c['name']: c['icon'] for c in categories}
    
    # 지출 목록 표시
    for expense in filtered_expenses:
        col1, col2, col3, col4, col5 = st.columns([1, 2, 3, 2, 1])
        
        with col1:
            st.write(f"**{expense.date.strftime('%m/%d')}**")
        
        with col2:
            icon = icon_map.get(expense.category, '📌')
            st.write(f"{icon} {expense.category}")
        
        with col3:
            st.write(expense.description or "-")
        
        with col4:
            st.write(f"**{expense.amount:,}원**")
        
        with col5:
            if st.button("🗑️", key=f"del_{expense.id}", help="삭제"):
                repos['expense'].delete(expense.id)
                st.rerun()
        
        st.markdown("---")


def render_analysis(analytics: ExpenseAnalytics, year: int, month: int):
    """분석 리포트 화면"""
    st.markdown('<h1 class="main-header">📈 분석 리포트</h1>', unsafe_allow_html=True)
    
    # 탭 구성
    tab1, tab2, tab3 = st.tabs(["📊 월간 비교", "🔥 상세 분석", "📉 트렌드"])
    
    with tab1:
        st.subheader("최근 6개월 지출 비교")
        
        monthly_df = analytics.get_monthly_comparison(months=6)
        
        if not monthly_df.empty and monthly_df['total'].sum() > 0:
            fig = go.Figure()
            
            fig.add_trace(go.Bar(
                x=monthly_df['year_month'],
                y=monthly_df['total'],
                name='지출',
                marker_color='#4ECDC4',
                text=[f"{v:,}" for v in monthly_df['total']],
                textposition='outside'
            ))
            
            fig.add_trace(go.Scatter(
                x=monthly_df['year_month'],
                y=monthly_df['budget'],
                name='예산',
                line=dict(color='#FF6B6B', width=2, dash='dash'),
                mode='lines+markers'
            ))
            
            fig.update_layout(
                barmode='group',
                hovermode='x unified',
                legend=dict(orientation='h', yanchor='bottom', y=1.02),
                yaxis_title='금액 (원)',
                height=400
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # 통계 테이블
            st.subheader("월별 상세")
            display_df = monthly_df[['year_month', 'total', 'budget', 'usage_rate']].copy()
            display_df.columns = ['년월', '지출액', '예산', '사용률(%)']
            display_df['지출액'] = display_df['지출액'].apply(lambda x: f"{x:,}원")
            display_df['예산'] = display_df['예산'].apply(lambda x: f"{x:,}원" if x > 0 else "미설정")
            display_df['사용률(%)'] = display_df['사용률(%)'].apply(lambda x: f"{x:.1f}%")
            
            st.dataframe(display_df, use_container_width=True, hide_index=True)
        else:
            st.info("지출 데이터가 없습니다.")
    
    with tab2:
        st.subheader(f"{year}년 {month}월 상세 분석")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("#### 카테고리별 지출")
            category_df = analytics.get_category_breakdown(year, month)
            
            if not category_df.empty:
                fig = px.bar(
                    category_df,
                    x='amount',
                    y='category',
                    orientation='h',
                    text=[f"{v:,}원 ({p}%)" for v, p in zip(category_df['amount'], category_df['percentage'])],
                    color='amount',
                    color_continuous_scale='Viridis'
                )
                
                fig.update_layout(
                    showlegend=False,
                    coloraxis_showscale=False,
                    yaxis={'categoryorder': 'total ascending'},
                    height=350
                )
                
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("데이터가 없습니다.")
        
        with col2:
            st.markdown("#### 요일별 지출 패턴")
            weekday_df = analytics.get_weekday_pattern(year, month)
            
            if weekday_df['total'].sum() > 0:
                fig = go.Figure()
                
                fig.add_trace(go.Scatterpolar(
                    r=weekday_df['average'].tolist() + [weekday_df['average'].iloc[0]],
                    theta=weekday_df['weekday'].tolist() + [weekday_df['weekday'].iloc[0]],
                    fill='toself',
                    fillcolor='rgba(78, 205, 196, 0.3)',
                    line=dict(color='#4ECDC4')
                ))
                
                fig.update_layout(
                    polar=dict(
                        radialaxis=dict(visible=True)
                    ),
                    showlegend=False,
                    height=350
                )
                
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("데이터가 없습니다.")
    
    with tab3:
        st.subheader("지출 트렌드 분석")
        
        daily_df = analytics.get_daily_trend(year, month)
        
        if not daily_df.empty and daily_df['amount'].sum() > 0:
            # 이동평균 추가
            daily_df['ma_7'] = daily_df['amount'].rolling(window=7, min_periods=1).mean()
            
            fig = go.Figure()
            
            fig.add_trace(go.Scatter(
                x=daily_df['date'],
                y=daily_df['amount'],
                mode='markers',
                name='일별 지출',
                marker=dict(size=8, color='#4ECDC4')
            ))
            
            fig.add_trace(go.Scatter(
                x=daily_df['date'],
                y=daily_df['ma_7'],
                mode='lines',
                name='7일 이동평균',
                line=dict(color='#FF6B6B', width=2)
            ))
            
            fig.update_layout(
                hovermode='x unified',
                legend=dict(orientation='h', yanchor='bottom', y=1.02),
                height=400
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # 인사이트
            st.subheader("💡 인사이트")
            
            summary = analytics.get_monthly_summary(year, month)
            weekday_df = analytics.get_weekday_pattern(year, month)
            
            if weekday_df['average'].sum() > 0:
                max_day = weekday_df.loc[weekday_df['average'].idxmax(), 'weekday']
                min_day = weekday_df.loc[weekday_df['average'].idxmin(), 'weekday']
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.info(f"📅 **{max_day}요일**에 가장 많이 지출해요")
                
                with col2:
                    st.info(f"✨ **{min_day}요일**에 가장 적게 지출해요")
                
                with col3:
                    if summary['top_category']:
                        st.info(f"🏷️ **{summary['top_category']}** 카테고리가 가장 커요")
        else:
            st.info("지출 데이터가 없습니다.")


def render_budget_settings(repos: dict):
    """예산 설정 화면"""
    st.markdown('<h1 class="main-header">⚙️ 예산 설정</h1>', unsafe_allow_html=True)
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("새 예산 설정")
        
        today = date.today()
        
        with st.form("budget_form"):
            col_a, col_b = st.columns(2)
            
            with col_a:
                budget_year = st.selectbox(
                    "년도",
                    options=list(range(today.year - 1, today.year + 2)),
                    index=1
                )
            
            with col_b:
                budget_month = st.selectbox(
                    "월",
                    options=list(range(1, 13)),
                    index=today.month - 1
                )
            
            budget_amount = st.number_input(
                "예산 금액 (원)",
                min_value=0,
                max_value=100000000,
                step=10000,
                value=500000
            )
            
            submitted = st.form_submit_button("💾 예산 설정", use_container_width=True)
            
            if submitted:
                year_month = f"{budget_year}-{budget_month:02d}"
                repos['budget'].set_budget(year_month, budget_amount)
                st.success(f"✅ {year_month} 예산이 {budget_amount:,}원으로 설정되었습니다!")
                st.rerun()
    
    with col2:
        st.subheader("설정된 예산 목록")
        
        budgets = repos['budget'].get_all_budgets()
        
        if budgets:
            for budget in budgets:
                col_a, col_b = st.columns([3, 1])
                
                with col_a:
                    st.write(f"**{budget.year_month}** : {budget.amount:,}원")
                
                with col_b:
                    pass  # 삭제 버튼 등 추가 가능
                
                st.markdown("---")
        else:
            st.info("설정된 예산이 없습니다.")
    
    # 추천 예산
    st.markdown("---")
    st.subheader("💡 예산 추천")
    
    # 최근 3개월 평균 계산
    analytics = get_analytics()
    monthly_df = analytics.get_monthly_comparison(months=3)
    
    if not monthly_df.empty and monthly_df['total'].sum() > 0:
        avg_spending = monthly_df['total'].mean()
        st.info(f"최근 3개월 평균 지출: **{int(avg_spending):,}원**")
        st.caption("예산은 평균 지출의 90~110% 수준으로 설정하는 것을 추천합니다.")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("절약 목표", f"{int(avg_spending * 0.9):,}원", "-10%")
        
        with col2:
            st.metric("현상 유지", f"{int(avg_spending):,}원", "0%")
        
        with col3:
            st.metric("여유 예산", f"{int(avg_spending * 1.1):,}원", "+10%")
    else:
        st.info("지출 데이터가 쌓이면 예산 추천을 받을 수 있습니다.")


if __name__ == "__main__":
    main()