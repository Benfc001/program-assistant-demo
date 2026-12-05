import streamlit as st
from assistant import answer

st.set_page_config(page_title="Clear Path Helper")

st.title("Clear Path Wellness & Recovery")
st.caption(
    "Demo website helper. I answer questions about our programs using our "
    "website. I can't give medical advice, and please don't share personal "
    "information here. In an emergency call 911. For crisis support call or "
    "text 988."
)

if "messages" not in st.session_state:
    st.session_state.messages = []

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

question = st.chat_input("Ask a question about our programs")
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        with st.spinner("Looking that up..."):
            reply = answer(question)
        st.markdown(reply)
    st.session_state.messages.append({"role": "assistant", "content": reply})