import streamlit as st
import requests

from question_engine import generate_questions
from result_analyzer import analyze_results
from reference_engine import generate_references

st.title("Engineering Quiz Analyzer")

# ===== STEP 1: Session State =====
if "questions" not in st.session_state:
    st.session_state.questions = []
if "index" not in st.session_state:
    st.session_state.index = 0
if "answers" not in st.session_state:
    st.session_state.answers = []
if "submitted" not in st.session_state:
    st.session_state.submitted = False
if "review" not in st.session_state:
    st.session_state.review = []
if "roadmap_id" not in st.session_state:
    st.session_state.roadmap_id = ""
if "jwt_token" not in st.session_state:
    st.session_state.jwt_token = ""

# ===== STEP 2: Inputs =====
topic = st.text_input("Topic")
difficulty = st.selectbox("Difficulty", ["Beginner", "Intermediate", "Advanced"])
qtype = st.selectbox("Question Type", ["Theory", "Numerical", "Research"])

# ===== STEP 3: Generate Quiz =====
if st.button("Generate Quiz"):
    with st.spinner("Generating questions..."):
        questions = generate_questions(topic, difficulty, qtype)
    
    if not questions:
        st.error("❌ Quiz generation failed")
    else:
        st.session_state.questions = questions
        st.session_state.index = 0
        st.session_state.answers = []
        st.session_state.submitted = False
        st.session_state.review = []
        st.rerun()

# ===== STEP 4: Show Current Question =====
questions = st.session_state.questions
index = st.session_state.index

if questions and index < len(questions):
    q = questions[index]
    st.subheader(f"Question {index+1}/{len(questions)}")
    
    option_labels = ["A", "B", "C", "D"]
    choice = st.radio(q["question"], option_labels, 
                     format_func=lambda x: f"{x}. {q['options'][x]}")

    col1, col2 = st.columns([3,1])
    with col1:
        st.empty()
    with col2:
        if st.button("➡️ Next", type="primary"):
            st.session_state.answers.append(choice)
            st.session_state.index += 1
            st.rerun()

# ===== STEP 5: Submit Quiz =====
elif questions and st.session_state.index >= len(questions) and not st.session_state.submitted:
    st.info("🎉 Quiz completed! Ready to submit?")
    if st.button("✅ Submit Quiz", type="primary"):
        correct, wrong, weak, review = analyze_results(
            questions, st.session_state.answers
        )
        st.session_state.correct = correct
        st.session_state.wrong = wrong
        st.session_state.weak = weak
        st.session_state.review = review
        st.session_state.submitted = True
        st.rerun()

# ===== STEP 6: Results + Roadmap =====
if st.session_state.submitted:
    st.markdown("---")
    
    # Results
    col1, col2 = st.columns(2)
    col1.metric("✅ Correct", st.session_state.correct)
    col2.metric("❌ Wrong", st.session_state.wrong)
    
    st.subheader("📉 Weak Topics")
    if st.session_state.weak:
        for topic in st.session_state.weak:
            st.error(f"• {topic}")
    else:
        st.success("🎉 No weak topics!")

    # Roadmap Setup (shows ONCE)
    st.markdown("---")
    st.subheader("🔗 Connect Roadmap")
    
    col1, col2 = st.columns(2)
    with col1:
        roadmap_id = st.text_input("Roadmap ID", 
                                 value=st.session_state.roadmap_id,
                                 placeholder="64f8abc...")
    with col2:
        jwt_token = st.text_input("JWT Token", 
                                type="password",
                                value=st.session_state.jwt_token,
                                placeholder="eyJhbGci...")
    
    # Save to session
    st.session_state.roadmap_id = roadmap_id
    st.session_state.jwt_token = jwt_token
    
    # Update Button
    if st.session_state.roadmap_id and st.session_state.jwt_token and st.session_state.weak:
        if st.button("🚀 Update Roadmap", type="primary"):
            with st.spinner("Updating roadmap..."):
                try:
                    response = requests.post(
                        f"http://localhost:5000/api/roadmaps/{st.session_state.roadmap_id}/quiz-update",
                        json={
                            "roadmapId": st.session_state.roadmap_id,
                            "weakTopics": st.session_state.weak
                        },
                        headers={
                            "Authorization": f"Bearer {st.session_state.jwt_token}",
                            "Content-Type": "application/json"
                        },
                        timeout=10
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        st.balloons()
                        st.success(f"✅ {data.get('stepsUpdated', 0)} steps updated!")
                    else:
                        st.error(f"❌ {response.status_code}")
                        st.json(response.text)
                except Exception as e:
                    st.error(f"Connection error: {e}")

# ===== STEP 7: Review =====
    st.markdown("---")
    st.header("📝 Detailed Review")
    for i, r in enumerate(st.session_state.review, start=1):
        with st.expander(f"Q{i}: {r['question'][:50]}..."):
            for key, val in r["options"].items():
                if key == r["correct_answer"]:
                    st.markdown(f"✅ **{key}. {val}**")
                elif key == r["user_answer"]:
                    st.markdown(f"❌ **{key}. {val}**")
                else:
                    st.write(f"{key}. {val}")
            
            st.caption(f"Topic: {r.get('topic', 'N/A')}")

# ===== STEP 8: References =====
    if st.session_state.weak:
        st.markdown("---")
        with st.expander("📚 Study References"):
            refs = generate_references(st.session_state.weak)
            st.markdown(refs)