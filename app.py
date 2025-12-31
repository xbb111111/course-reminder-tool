import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from plyer import notification
import time
import os

# -------------------------- 页面基础配置 --------------------------
st.set_page_config(
    page_title="课程表智能提醒工具",
    page_icon="📚",
    layout="wide"
)

# -------------------------- 初始化数据 --------------------------
# 定义课程表列名
COLUMNS = ["课程名称", "星期", "开始时间", "结束时间", "教室", "备注"]

# 初始化会话状态（保存课程数据）
if "courses" not in st.session_state:
    st.session_state.courses = pd.DataFrame(columns=COLUMNS)

# -------------------------- 辅助函数 --------------------------
def get_weekday():
    """获取当前星期（1-7，对应周一到周日）"""
    return datetime.now().weekday() + 1

def check_reminder(course):
    """检查是否需要提醒该课程"""
    now = datetime.now()
    # 转换课程时间为datetime对象
    course_start = datetime.strptime(course["开始时间"], "%H:%M")
    course_start = now.replace(hour=course_start.hour, minute=course_start.minute, second=0)
    
    # 提前15分钟提醒
    reminder_time = course_start - timedelta(minutes=15)
    
    # 判断是否在提醒时间段内
    if reminder_time <= now < course_start:
        return True
    return False

def send_notification(course):
    """发送桌面提醒"""
    title = "课程提醒"
    message = f"你有一门课程即将开始！\n课程：{course['课程名称']}\n时间：{course['开始时间']}-{course['结束时间']}\n教室：{course['教室']}"
    notification.notify(
        title=title,
        message=message,
        app_name="课程表提醒工具",
        timeout=10  # 提醒显示10秒
    )

# -------------------------- 页面布局 --------------------------
st.title("📚 校园课程表智能提醒工具")
st.divider()

# 侧边栏：课程管理
with st.sidebar:
    st.header("课程管理")
    
    # 1. 手动添加课程
    st.subheader("添加新课程")
    course_name = st.text_input("课程名称")
    weekday = st.selectbox("星期", [1,2,3,4,5,6,7], format_func=lambda x: f"周{x}")
    start_time = st.time_input("开始时间").strftime("%H:%M")
    end_time = st.time_input("结束时间").strftime("%H:%M")
    classroom = st.text_input("教室")
    remark = st.text_input("备注（可选）")
    
    # 添加课程按钮
    if st.button("添加课程", type="primary"):
        if course_name and classroom:
            new_course = pd.DataFrame([{
                "课程名称": course_name,
                "星期": weekday,
                "开始时间": start_time,
                "结束时间": end_time,
                "教室": classroom,
                "备注": remark
            }])
            st.session_state.courses = pd.concat([st.session_state.courses, new_course], ignore_index=True)
            st.success("课程添加成功！")
        else:
            st.error("课程名称和教室不能为空！")
    
    st.divider()
    
    # 2. 导入Excel课程表
    st.subheader("导入Excel课程表")
    uploaded_file = st.file_uploader("上传Excel文件", type=["xlsx"])
    if uploaded_file is not None:
        try:
            df = pd.read_excel(uploaded_file)
            # 检查列名是否匹配
            if list(df.columns) == COLUMNS:
                st.session_state.courses = df
                st.success("Excel课程表导入成功！")
            else:
                st.error(f"Excel列名错误，需要包含：{COLUMNS}")
        except Exception as e:
            st.error(f"导入失败：{str(e)}")
    
    st.divider()
    
    # 3. 清空课程表（移除了不兼容的danger参数）
    if st.button("清空课程表", type="secondary"):
        st.session_state.courses = pd.DataFrame(columns=COLUMNS)
        st.warning("课程表已清空！")

# 主页面：课程展示和提醒
tab1, tab2 = st.tabs(["今日课程", "全部课程"])

# 标签1：今日课程
with tab1:
    st.header(f"今日课程（周{get_weekday()}）")
    # 筛选今日课程
    today_courses = st.session_state.courses[st.session_state.courses["星期"] == get_weekday()]
    
    if today_courses.empty:
        st.info("今日无课程，好好休息！")
    else:
        # 按开始时间排序
        today_courses["开始时间_sort"] = pd.to_datetime(today_courses["开始时间"], format="%H:%M")
        today_courses = today_courses.sort_values("开始时间_sort").drop("开始时间_sort", axis=1)
        
        # 显示今日课程
        st.dataframe(today_courses, use_container_width=True, hide_index=True)
        
        # 检查并发送提醒
        st.divider()
        st.subheader("🔔 智能提醒")
        reminder_flag = False
        for _, course in today_courses.iterrows():
            if check_reminder(course):
                reminder_flag = True
                st.warning(f"即将上课：{course['课程名称']}（{course['开始时间']}，{course['教室']}）")
                # 发送桌面通知
                send_notification(course)
        
        if not reminder_flag:
            st.info("暂无即将开始的课程")

# 标签2：全部课程
with tab2:
    st.header("全部课程")
    if st.session_state.courses.empty:
        st.info("课程表为空，请添加课程！")
    else:
        # 显示全部课程
        st.dataframe(st.session_state.courses, use_container_width=True, hide_index=True)
        
        # 导出课程表
        st.divider()
        st.subheader("导出课程表")
        csv_data = st.session_state.courses.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="下载为CSV文件",
            data=csv_data,
            file_name="课程表.csv",
            mime="text/csv"
        )
        
        # 修复Excel下载（改用BytesIO处理）
        from io import BytesIO
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            st.session_state.courses.to_excel(writer, index=False, sheet_name='课程表')
        output.seek(0)
        st.download_button(
            label="下载为Excel文件",
            data=output,
            file_name="课程表.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

# -------------------------- 自动刷新 --------------------------
# 设置页面每60秒自动刷新，检查提醒
st_autorefresh = st.empty()
st_autorefresh.markdown(f"""
    <meta http-equiv="refresh" content="60">
    <p style='color: gray; font-size: 12px;'>页面将每60秒自动刷新，检查课程提醒</p>
""", unsafe_allow_html=True)