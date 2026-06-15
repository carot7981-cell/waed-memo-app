from __future__ import annotations

import csv
import io
from datetime import datetime
from pathlib import Path
from typing import Iterable

import streamlit as st


APP_TITLE = "병동 라운딩 메모앱"
WARDS = ["2병동", "3병동", "5병동"]
STATUSES = ["확인 중", "확인 완료"]
SAMPLE_MEMOS = [
    {
        "ward": "2병동",
        "patient": "김OO 601-2",
        "memo": "오전 라운딩 전 혈압 재확인 필요",
        "status": "확인 중",
        "created_at": "2026-06-11 08:10",
    },
    {
        "ward": "3병동",
        "patient": "이OO 312-1",
        "memo": "보호자 문의 내용 담당자에게 전달 예정",
        "status": "확인 중",
        "created_at": "2026-06-11 08:25",
    },
    {
        "ward": "5병동",
        "patient": "박OO 508-3",
        "memo": "검사 이동 시간 확인 완료",
        "status": "확인 완료",
        "created_at": "2026-06-11 08:40",
    },
]


def setup_page() -> None:
    st.set_page_config(page_title=APP_TITLE, page_icon="📝", layout="wide")
    st.markdown(
        """
        <style>
        .main .block-container { padding-top: 2rem; max-width: 1180px; }
        .memo-card {
            border: 1px solid #d7dee8;
            border-radius: 8px;
            padding: 0.9rem 1rem;
            margin-bottom: 0.75rem;
            background: #ffffff;
        }
        .memo-meta { color: #5d6878; font-size: 0.9rem; margin-bottom: 0.35rem; }
        .memo-text { color: #1f2937; white-space: pre-wrap; line-height: 1.45; }
        .notice {
            border-left: 4px solid #2f6f9f;
            background: #eef6fb;
            padding: 0.85rem 1rem;
            border-radius: 6px;
            color: #203040;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def find_logo() -> Path | None:
    logo_words = ("logo", "brand", "icon", "로고")
    extensions = {".png", ".jpg", ".jpeg", ".webp"}
    for file_path in Path(".").iterdir():
        if file_path.is_file() and file_path.suffix.lower() in extensions:
            if any(word in file_path.stem.lower() for word in logo_words):
                return file_path
    return None


def initialize_state() -> None:
    if "memos" not in st.session_state:
        st.session_state.memos = []
    if "next_id" not in st.session_state:
        st.session_state.next_id = 1


def add_memo(ward: str, patient: str, memo: str, status: str) -> bool:
    clean_patient = patient.strip()
    clean_memo = memo.strip()
    if not clean_patient or not clean_memo:
        st.warning("환자 식별 정보와 메모를 모두 입력해 주세요.")
        return False

    st.session_state.memos.append(
        {
            "id": st.session_state.next_id,
            "ward": ward,
            "patient": clean_patient,
            "memo": clean_memo,
            "status": status,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
    )
    st.session_state.next_id += 1
    st.success("메모를 추가했습니다.")
    return True


def delete_memo(memo_id: int) -> None:
    st.session_state.memos = [
        memo for memo in st.session_state.memos if memo["id"] != memo_id
    ]
    st.success("메모를 삭제했습니다.")


def load_sample_memos() -> None:
    for sample in SAMPLE_MEMOS:
        st.session_state.memos.append(
            {"id": st.session_state.next_id, **sample}
        )
        st.session_state.next_id += 1
    st.success("비식별 샘플 메모를 불러왔습니다.")


def normalize_imported_row(row: dict[str, str], fallback_ward: str) -> dict[str, str]:
    ward = row.get("ward") or row.get("병동") or fallback_ward
    patient = row.get("patient") or row.get("환자") or row.get("환자 식별 정보") or "미기재"
    memo = row.get("memo") or row.get("메모") or row.get("특이사항") or ""
    status = row.get("status") or row.get("상태") or "확인 중"
    created_at = row.get("created_at") or row.get("작성 시간") or datetime.now().strftime("%Y-%m-%d %H:%M")
    if ward not in WARDS:
        ward = fallback_ward
    if status not in STATUSES:
        status = "확인 중"
    return {
        "ward": ward,
        "patient": patient.strip() or "미기재",
        "memo": memo.strip(),
        "status": status,
        "created_at": created_at,
    }


def import_uploaded_file(uploaded_file, fallback_ward: str) -> int:
    if uploaded_file is None:
        return 0

    content = uploaded_file.getvalue().decode("utf-8-sig")
    imported: list[dict[str, str]] = []

    if uploaded_file.name.lower().endswith(".csv"):
        reader = csv.DictReader(io.StringIO(content))
        for row in reader:
            item = normalize_imported_row(row, fallback_ward)
            if item["memo"]:
                imported.append(item)
    else:
        for line in content.splitlines():
            text = line.strip()
            if text:
                imported.append(
                    {
                        "ward": fallback_ward,
                        "patient": "업로드 메모",
                        "memo": text,
                        "status": "확인 중",
                        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    }
                )

    for item in imported:
        st.session_state.memos.append({"id": st.session_state.next_id, **item})
        st.session_state.next_id += 1
    return len(imported)


def build_txt(memos: Iterable[dict]) -> str:
    lines = [APP_TITLE, f"내보낸 시간: {datetime.now().strftime('%Y-%m-%d %H:%M')}", ""]
    for memo in memos:
        lines.extend(
            [
                f"[{memo['ward']}] {memo['patient']} - {memo['status']}",
                f"작성 시간: {memo['created_at']}",
                f"메모: {memo['memo']}",
                "",
            ]
        )
    return "\n".join(lines)


def build_csv(memos: Iterable[dict]) -> str:
    output = io.StringIO()
    writer = csv.DictWriter(
        output, fieldnames=["ward", "patient", "memo", "status", "created_at"]
    )
    writer.writeheader()
    for memo in memos:
        writer.writerow(
            {
                "ward": memo["ward"],
                "patient": memo["patient"],
                "memo": memo["memo"],
                "status": memo["status"],
                "created_at": memo["created_at"],
            }
        )
    return output.getvalue()


def render_header() -> None:
    logo = find_logo()
    if logo:
        col_logo, col_title = st.columns([1, 5])
        with col_logo:
            st.image(str(logo), use_container_width=True)
        with col_title:
            st.title(APP_TITLE)
            st.caption("2병동, 3병동, 5병동별 환자 업무 메모를 빠르게 적고 확인합니다.")
    else:
        st.title(APP_TITLE)
        st.caption("2병동, 3병동, 5병동별 환자 업무 메모를 빠르게 적고 확인합니다.")

    st.markdown(
        """
        <div class="notice">
        개인정보 보호를 위해 환자 전체 이름, 주민등록번호, 연락처, 주소, 자세한 진단명 같은 민감정보는 입력하지 마세요.
        병원 내부 기준에 맞는 최소 식별 정보만 사용해 주세요.
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_input_panel() -> None:
    st.subheader("메모 입력")
    with st.form("memo_form", clear_on_submit=True):
        ward = st.radio("병동 선택", WARDS, horizontal=True)
        patient = st.text_input("환자 이름 또는 최소 식별 정보", placeholder="예: 김OO 601-2")
        memo = st.text_area("특이사항 또는 확인 메모", placeholder="예: 오전 라운딩 전 혈압 재확인 필요")
        status = st.selectbox("상태", STATUSES)
        submitted = st.form_submit_button("메모 추가", use_container_width=True)
    if submitted:
        add_memo(ward, patient, memo, status)

    left, right = st.columns(2)
    with left:
        if st.button("샘플 메모 불러오기", use_container_width=True):
            load_sample_memos()
    with right:
        uploaded = st.file_uploader("CSV 또는 TXT 불러오기", type=["csv", "txt"])
        if uploaded:
            count = import_uploaded_file(uploaded, fallback_ward=ward)
            if count:
                st.success(f"{count}개 메모를 불러왔습니다.")
            else:
                st.info("불러올 수 있는 메모가 없습니다.")


def render_summary() -> None:
    st.subheader("병동별 현황")
    cols = st.columns(len(WARDS))
    for index, ward in enumerate(WARDS):
        count = sum(1 for memo in st.session_state.memos if memo["ward"] == ward)
        pending = sum(
            1
            for memo in st.session_state.memos
            if memo["ward"] == ward and memo["status"] == "확인 중"
        )
        cols[index].metric(ward, f"{count}개", f"확인 중 {pending}개")


def render_memo_card(memo: dict) -> None:
    st.markdown(
        f"""
        <div class="memo-card">
            <div class="memo-meta">{memo['patient']} | {memo['status']} | {memo['created_at']}</div>
            <div class="memo-text">{memo['memo']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("삭제", key=f"delete_{memo['id']}"):
        delete_memo(memo["id"])
        st.rerun()


def render_memo_lists() -> None:
    st.subheader("병동별 메모 목록")
    tabs = st.tabs(WARDS)
    for tab, ward in zip(tabs, WARDS):
        with tab:
            ward_memos = [memo for memo in st.session_state.memos if memo["ward"] == ward]
            if not ward_memos:
                st.info(f"{ward}에 등록된 메모가 없습니다.")
            for memo in reversed(ward_memos):
                render_memo_card(memo)


def render_downloads() -> None:
    st.subheader("전체 메모 다운로드")
    memos = st.session_state.memos
    if not memos:
        st.info("다운로드할 메모가 없습니다. 샘플 메모를 불러오거나 새 메모를 추가해 주세요.")
        return

    col_txt, col_csv = st.columns(2)
    with col_txt:
        st.download_button(
            "TXT 다운로드",
            data=build_txt(memos),
            file_name="ward_rounding_memos.txt",
            mime="text/plain",
            use_container_width=True,
        )
    with col_csv:
        st.download_button(
            "CSV 다운로드",
            data=build_csv(memos).encode("utf-8-sig"),
            file_name="ward_rounding_memos.csv",
            mime="text/csv",
            use_container_width=True,
        )


def main() -> None:
    setup_page()
    initialize_state()
    render_header()

    input_col, list_col = st.columns([0.9, 1.4], gap="large")
    with input_col:
        render_input_panel()
        render_downloads()
    with list_col:
        render_summary()
        render_memo_lists()


if __name__ == "__main__":
    main()
