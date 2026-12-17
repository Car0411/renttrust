import streamlit as st
import json
import os
import pandas as pd

st.set_page_config(page_title="RentTrust 租客背景审查系统", page_icon="🏠", layout="wide")

# ==================== 简易密码保护（保护客户隐私） ====================
APP_PASSWORD = "8888"  # 你可以随时把这里的密码改成你喜欢的数字或字母

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    st.title("🔒 RentTrust 经纪人专属后台")
    pwd = st.text_input("请输入访问密码（默认 8888）:", type="password")
    if st.button("登录系统", type="primary"):
        if pwd == APP_PASSWORD:
            st.session_state.authenticated = True
            st.rerun()
        else:
            st.error("密码错误，请重试！")
    st.stop()

# ==================== 核心数据读写 ====================
DB_FILE = "tenants_data.json"

def load_data():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    else:
        default_data = [
            {
                "name": "Ahmad Razak",
                "ic_no": "920512-10-5541",
                "occupation": "Senior Engineer (Petronas)",
                "monthly_income": 6500.0,
                "ctos_clear": True,
                "employer_verified": True,
                "late_payments": 0,
                "landlord_rating": 4.8
            },
            {
                "name": "Kevin Tan",
                "ic_no": "881103-14-6219",
                "occupation": "Sales Executive",
                "monthly_income": 3000.0,
                "ctos_clear": False,
                "employer_verified": False,
                "late_payments": 3,
                "landlord_rating": 2.2
            }
        ]
        save_data(default_data)
        return default_data

def save_data(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

db = load_data()

# 侧边栏：云端数据备份与恢复（手机电脑通用）
with st.sidebar:
    st.header("☁️ 云端数据备份")
    st.caption("免费云端重启可能会重置临时数据，建议录入新客户后下载备份文件保存在手机/电脑。")
    json_str = json.dumps(db, ensure_ascii=False, indent=4)
    st.download_button(
        label="⬇️ 下载最新客户数据库备份",
        data=json_str,
        file_name="tenants_backup.json",
        mime="application/json"
    )
    uploaded_file = st.file_uploader("⬆️ 恢复历史数据库 (.json)", type=["json"])
    if uploaded_file is not None:
        restored_data = json.load(uploaded_file)
        save_data(restored_data)
        st.success("数据已恢复！请刷新页面查看。")

# 主界面
st.title("🏠 RentTrust 租客背景风险评估系统")
st.caption(f"专业房产中介风控辅助工具 | 当前收录 **{len(db)}** 位租客档案")

tab1, tab2, tab3 = st.tabs(["🔍 租客背景审查 & 报告", "➕ 录入新租客", "📋 租客数据库总览"])

with tab1:
    st.subheader("选择租客并评估财务风险")
    col1, col2 = st.columns([2, 1])
    with col1:
        tenant_names = [f"{t['name']} ({t['ic_no']})" for t in db]
        selected_option = st.selectbox("选择要审查的租客（支持直接打字搜索）:", tenant_names)
    with col2:
        target_rent = st.number_input("输入目标房产月租金 (RM):", min_value=100.0, value=1800.0, step=100.0)

    if selected_option:
        idx = tenant_names.index(selected_option)
        t = db[idx]
        ratio = t["monthly_income"] / target_rent

        risk_flags = []
        if ratio < 3.0:
            risk_flags.append(f"收入租金比偏低 ({ratio:.1f}倍，建议≥3倍)")
        if not t["ctos_clear"]:
            risk_flags.append("CTOS 存在不良信用/诉讼记录")
        if not t["employer_verified"]:
            risk_flags.append("雇主信息/收入证明尚未核实")
        if t["late_payments"] > 0:
            risk_flags.append(f"历史有 {t['late_payments']} 次拖欠租金记录")
        if t["landlord_rating"] < 3.5:
            risk_flags.append(f"前房东评分较低 ({t['landlord_rating']}/5.0)")

        st.divider()
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("申报月薪", f"RM {t['monthly_income']:,.0f}", f"租金覆盖 {ratio:.1f} 倍")
        m2.metric("CTOS 信用状态", "良好 ✅" if t["ctos_clear"] else "异常 ❌")
        m3.metric("雇主/工资单核实", "已确认 ✅" if t["employer_verified"] else "待核实 ⚠️")
        m4.metric("前房东评分", f"{t['landlord_rating']} / 5.0", f"历史拖欠 {t['late_payments']} 次")

        if len(risk_flags) == 0:
            verdict_text = "🟢 低风险 (LOW RISK) - 强烈推荐签约"
            advice_text = "租客财务状况稳健、信用良好，可按标准流程签约。"
            st.success(f"**综合评估：{verdict_text}** — {advice_text}")
        elif len(risk_flags) <= 2:
            verdict_text = "🟡 中等风险 (MEDIUM RISK) - 建议附加条件"
            advice_text = "建议要求补充3个月Bank Statement、提高Security Deposit或增加担保人。"
            st.warning(f"**综合评估：{verdict_text}** — {advice_text}")
        else:
            verdict_text = "🔴 高风险 (HIGH RISK) - 谨慎签约 / 建议拒绝"
            advice_text = "多项风控指标未达标，违约风险较高，建议重新考虑其他租客。"
            st.error(f"**综合评估：{verdict_text}** — {advice_text}")

        if risk_flags:
            st.write("**⚠️ 检测到的风险提示：** " + "；".join(risk_flags))

        st.subheader("📤 一键复制屋主评估报告 (WhatsApp / Email)")
        report_content = f"""📋 *RENTTRUST 租客背景评估报告*
• 租客姓名: {t['name']} ({t['ic_no']})
• 职业背景: {t['occupation']}
• 财务评估: 月薪 RM {t['monthly_income']:,.2f} | 目标月租 RM {target_rent:,.2f} (覆盖率 {ratio:.1f}x)
• 信用核查: CTOS {'良好' if t['ctos_clear'] else '异常'} | 雇主核实 {'已确认' if t['employer_verified'] else '待核实'}
• 过往履历: 拖欠 {t['late_payments']} 次 | 前房东评分 {t['landlord_rating']}/5.0
----------------------------------------
综合评级: {verdict_text}
专业建议: {advice_text}"""
        st.code(report_content, language="text")

with tab2:
    st.subheader("录入新租客背景资料")
    with st.form("add_tenant_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            name = st.text_input("1. 租客全名 *")
            ic_no = st.text_input("2. IC / 护照号码 *")
            occupation = st.text_input("3. 职业及公司名称")
            monthly_income = st.number_input("4. 申报月收入 (RM) *", min_value=0.0, value=4000.0, step=500.0)
        with c2:
            ctos_clear = st.checkbox("5. CTOS 信用记录良好（无诉讼/黑名单）", value=True)
            employer_verified = st.checkbox("6. 雇主及工资单 (Payslip) 已核实", value=True)
            late_payments = st.number_input("7. 过往拖欠租金次数", min_value=0, value=0, step=1)
            landlord_rating = st.slider("8. 前房东综合评分 (1.0 - 5.0 分)", 1.0, 5.0, 4.5, 0.1)

        submitted = st.form_submit_button("💾 保存租客档案", type="primary")
        if submitted:
            if not name or not ic_no:
                st.error("请至少填写【租客全名】和【IC / 护照号码】！")
            else:
                new_tenant = {
                    "name": name.strip(),
                    "ic_no": ic_no.strip(),
                    "occupation": occupation.strip() if occupation else "未填写",
                    "monthly_income": monthly_income,
                    "ctos_clear": ctos_clear,
                    "employer_verified": employer_verified,
                    "late_payments": int(late_payments),
                    "landlord_rating": float(landlord_rating)
                }
                db.append(new_tenant)
                save_data(db)
                st.success(f"✅ 租客 **{name}** 的档案已保存！别忘了在左侧边栏下载最新备份。")

with tab3:
    st.subheader("所有已收录租客名单")
    if db:
        df = pd.DataFrame(db)
        df.columns = ["姓名", "IC/护照号", "职业背景", "月收入(RM)", "CTOS良好", "雇主已核实", "拖欠次数", "前房东评分"]
        st.dataframe(df, use_container_width=True)
