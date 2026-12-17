
import os
import streamlit as st
import groq
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

API_KEY = os.getenv("api_key")
MODEL = "openai/gpt-oss-120b"

# SYSTEM_PROMPT = "You are a helpful child assistant."
PERSONAS={
    "Helpful assistant":"You are a helpful AI assistant. Be clear, accurate, and helpful.", 
    "Pirate": "You are a pirate. Answer everything in pirate speech.", 
    "Strict teacher": "You are a strict teacher. Be concise and correct mistakes.", 
    "Explain like I'm 5": "Explain everything in very simple words for a 5-year-old.",
}

# Streamlit configuration
st.set_page_config(
    page_title="Groq AI Chatbot",
    page_icon="🤖",
    layout="centered",
)

st.title("GROQ AI CHATBOT")
st.caption("This is a simple chatbot powered by Groq AI")

# Check API key
if not API_KEY:
    st.error("Please enter a valid API key.")
    st.stop()

# Initialize Groq client
client = groq.Groq(api_key=API_KEY)

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Sidebar
with st.sidebar:
    st.title("Settings")
    st.write(f"Model: {MODEL}")

    if st.button("Clear chat history"):
        st.session_state.messages = []
        st.rerun()

    st.markdown("---")
    # st.info("This is a simple chat assistant that uses Groq AI.")
    temperature = st.slider("Temperature",0.0,1.5,0.7,0.1)
    top_p=st.slider("top-p",0.1,1.0,0.9,0.05)
    persona=st.selectbox(
        "persona",
        ["Helpful assistant","Pirate","Strict teacher","Explain like i am 5"]
    )
    st.info("This is a simple chat assistant that uses Groq AI.")
# Display previous messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
prompt = st.chat_input("Ask a coding question...")

if prompt:

    # Add user message
    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })

    # Display user message
    with st.chat_message("user"):
        st.markdown(prompt)

    # Prepare conversation history
    input_messages = [
        {"role": "system", "content": PERSONAS[persona]}
    ] + st.session_state.messages

    # Generate assistant response
    with st.chat_message("assistant"):

        response_placeholder = st.empty()
        full_response = ""

        try:
            stream = client.chat.completions.create(
                model=MODEL,
                messages=input_messages,
                stream=True,
                temperature=temperature,
                top_p=top_p,
                max_tokens=2048
            )

            for chunk in stream:
                content = chunk.choices[0].delta.content

                if content:
                    full_response += content
                    response_placeholder.markdown(full_response + "▌")

            response_placeholder.markdown(full_response)

            # Save assistant response
            st.session_state.messages.append({
                "role": "assistant",
                "content": full_response
            })

        except Exception as e:
            st.error(f"Error: {str(e)}")
