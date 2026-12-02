import streamlit as st
import sys
from pathlib import Path

# Allow importing files from src folder
sys.path.append(str(Path(__file__).parent / "src"))

from rag_pipeline import generate_answer
from calculator import (
    calculate_voltage,
    calculate_current,
    calculate_resistance
)

# Page configuration
st.set_page_config(
    page_title="Electronics Book Assistant",
    page_icon="📘",
    layout="centered"
)

st.title("📘 Electronics Book Assistant")
st.write("Ask questions from your Electronics textbooks.")

# Create two tabs
tab1, tab2 = st.tabs(["📚 Book Assistant", "🧮 Calculator"])


# ---------------- BOOK ASSISTANT ----------------

with tab1:

    st.subheader("Ask Your Electronics Questions")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Display previous messages
    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

            # Display retrieved textbook passages
            if message["role"] == "assistant" and "sources" in message:
                with st.expander("🔎 View Retrieved Textbook Passages"):
                    for source in message["sources"]:
                        st.markdown(f"**Book:** {source['book']}")
                        st.markdown(f"**Section:** {source['section']}")
                        st.markdown(f"**PDF Page:** {source['page']}")
                        st.divider()

    # Get user question
    question = st.chat_input("Ask an electronics question...")

    if question:

        st.session_state.messages.append(
            {"role": "user", "content": question}
        )

        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):

            with st.spinner("Searching textbooks..."):

                try:
                    result = generate_answer(question)

                    answer = result["answer"]
                    sources = result["sources"]

                    st.markdown(answer)

                    # Display retrieved textbook passages
                    with st.expander("🔎 View Retrieved Textbook Passages"):
                        for source in sources:
                            st.markdown(f"**Book:** {source['book']}")
                            st.markdown(f"**Section:** {source['section']}")
                            st.markdown(f"**PDF Page:** {source['page']}")
                            st.divider()

                    # Save answer and passages in chat history
                    st.session_state.messages.append(
                        {
                            "role": "assistant",
                            "content": answer,
                            "sources": sources
                        }
                    )

                except Exception as e:
                    st.error(f"Error: {e}")


# ---------------- CALCULATOR ----------------

with tab2:

    st.subheader("Ohm's Law Calculator")

    operation = st.selectbox(
        "Choose what to calculate",
        ["Voltage", "Current", "Resistance"]
    )

    # -------- VOLTAGE --------

    if operation == "Voltage":

        current = st.number_input(
            "Current (A)",
            min_value=0.0,
            key="voltage_current"
        )

        resistance = st.number_input(
            "Resistance (Ω)",
            min_value=0.0,
            key="voltage_resistance"
        )

        if st.button("Calculate Voltage"):

            if resistance == 0:
                st.error("Resistance must be greater than zero.")

            else:
                result = calculate_voltage(current, resistance)

                st.success(f"Answer: {result['answer']}")
                st.write("Formula:", result["formula"])
                st.write("Substitution:", result["substitution"])
                st.write("Textbook:", result["source"]["book"])
                st.write("Section:", result["source"]["section"])
                st.write("PDF Page:", result["source"]["pdf_page"])

    # -------- CURRENT --------

    elif operation == "Current":

        voltage = st.number_input(
            "Voltage (V)",
            min_value=0.0,
            key="current_voltage"
        )

        resistance = st.number_input(
            "Resistance (Ω)",
            min_value=0.0,
            key="current_resistance"
        )

        if st.button("Calculate Current"):

            if resistance == 0:
                st.error("Resistance must be greater than zero.")

            else:
                result = calculate_current(voltage, resistance)

                st.success(f"Answer: {result['answer']}")
                st.write("Formula:", result["formula"])
                st.write("Substitution:", result["substitution"])
                st.write("Textbook:", result["source"]["book"])
                st.write("Section:", result["source"]["section"])
                st.write("PDF Page:", result["source"]["pdf_page"])

    # -------- RESISTANCE --------

    else:

        voltage = st.number_input(
            "Voltage (V)",
            min_value=0.0,
            key="resistance_voltage"
        )

        current = st.number_input(
            "Current (A)",
            min_value=0.0,
            key="resistance_current"
        )

        if st.button("Calculate Resistance"):

            if current == 0:
                st.error("Current must be greater than zero.")

            else:
                result = calculate_resistance(voltage, current)

                st.success(f"Answer: {result['answer']}")
                st.write("Formula:", result["formula"])
                st.write("Substitution:", result["substitution"])
                st.write("Textbook:", result["source"]["book"])
                st.write("Section:", result["source"]["section"])
                st.write("PDF Page:", result["source"]["pdf_page"])