import os
import sys
from pathlib import Path
import zipfile
import io

import streamlit as st
import pandas as pd
import requests
from dotenv import load_dotenv

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

# Load environment variables
load_dotenv()

# Configuration
BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")


def main():
    """Main Streamlit application."""

    st.set_page_config(
        page_title="Timetable Agent",
        page_icon="📅",
        layout="wide",
    )

    st.title("📅 Timetable Agent")
    st.markdown(
        """
        Upload a CSV file with your scheduling requirements and let AI generate an optimal timetable.
        """
    )

    # Sidebar for configuration
    with st.sidebar:
        st.header("Configuration")

        backend_url = st.text_input(
            "Backend API URL",
            value=BACKEND_URL,
            help="URL of the FastAPI backend",
        )

        st.markdown("---")

        st.subheader("About")
        st.markdown(
            """
            This application uses Google's Gemini LLM to generate optimal timetables
            based on your scheduling requirements.

            **Required CSV columns:**
            - Subject
            - Lecturer
            - WeeklyHours

            **Optional columns:**
            - Class (for class-wise timetables)
            - LecturerID
            - Priority (high/medium/low)
            - PreferredDays
            - Topics

            **Output:**
            - Master timetable (all classes)
            - Class-wise timetables (Monday-Saturday)
            - Lecturer-wise timetables (Monday-Saturday)
            """
        )

    # Main content area
    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("1. Upload CSV")

        uploaded_file = st.file_uploader(
            "Choose a CSV file",
            type=["csv"],
            help="Upload a CSV file with scheduling requirements",
        )

        if uploaded_file is not None:
            # Display uploaded file info
            st.success(f"✓ File uploaded: {uploaded_file.name}")

            # Show preview of uploaded data
            try:
                df_preview = pd.read_csv(uploaded_file)
                uploaded_file.seek(0)  # Reset file pointer

                st.markdown("**Preview:**")
                st.dataframe(df_preview.head(10), use_container_width=True)

                st.info(f"Total rows: {len(df_preview)}")

            except Exception as e:
                st.error(f"Error reading CSV: {str(e)}")

    with col2:
        st.subheader("2. Generate Timetable")

        # Optional parameters
        with st.expander("Advanced Options"):
            target_hours = st.number_input(
                "Target Total Hours (optional)",
                min_value=1,
                max_value=168,
                value=40,
                help="Target total hours for the timetable",
            )

        # Generate button
        generate_button = st.button(
            "🚀 Generate Timetable",
            type="primary",
            disabled=(uploaded_file is None),
            use_container_width=True,
        )

        if generate_button and uploaded_file is not None:
            with st.spinner("Generating timetable... This may take 10-30 seconds."):
                try:
                    # Prepare request
                    files = {"file": (uploaded_file.name, uploaded_file, "text/csv")}

                    # Call backend API
                    response = requests.post(
                        f"{backend_url}/generate",
                        files=files,
                        timeout=120,
                    )

                    if response.status_code == 200:
                        st.success("✓ All timetables generated successfully!")

                        # Save generated ZIP
                        zip_data = response.content

                        # Store in session state
                        st.session_state["generated_zip"] = zip_data
                        st.session_state["generated"] = True

                        # Extract and parse all three CSV files from ZIP
                        try:
                            with zipfile.ZipFile(io.BytesIO(zip_data), 'r') as zip_file:
                                # Read master timetable
                                master_csv = zip_file.read("master_timetable.csv")
                                st.session_state["master_csv"] = master_csv
                                st.session_state["master_df"] = pd.read_csv(io.BytesIO(master_csv))

                                # Read class-wise timetables
                                class_wise_csv = zip_file.read("class_wise_timetables.csv")
                                st.session_state["class_wise_csv"] = class_wise_csv
                                st.session_state["class_wise_df"] = pd.read_csv(io.BytesIO(class_wise_csv))

                                # Read lecturer-wise timetables
                                lecturer_wise_csv = zip_file.read("lecturer_wise_timetables.csv")
                                st.session_state["lecturer_wise_csv"] = lecturer_wise_csv
                                st.session_state["lecturer_wise_df"] = pd.read_csv(io.BytesIO(lecturer_wise_csv))

                        except Exception as e:
                            st.warning(f"Could not parse timetables: {str(e)}")

                    else:
                        st.error(
                            f"Error {response.status_code}: {response.text}"
                        )
                        st.session_state["generated"] = False

                except requests.exceptions.Timeout:
                    st.error(
                        "Request timed out. The backend may be processing a large file. "
                        "Please try again or check the backend logs."
                    )
                    st.session_state["generated"] = False

                except requests.exceptions.ConnectionError:
                    st.error(
                        f"Could not connect to backend at {backend_url}. "
                        "Please ensure the FastAPI server is running."
                    )
                    st.session_state["generated"] = False

                except Exception as e:
                    st.error(f"Unexpected error: {str(e)}")
                    st.session_state["generated"] = False

    # Display results if generated
    if st.session_state.get("generated", False):
        st.markdown("---")
        st.subheader("3. Review & Download")

        # Download buttons at the top
        col_d1, col_d2, col_d3, col_d4 = st.columns(4)

        with col_d1:
            if "generated_zip" in st.session_state:
                st.download_button(
                    label="📦 Download All (ZIP)",
                    data=st.session_state["generated_zip"],
                    file_name="timetables_generated.zip",
                    mime="application/zip",
                    use_container_width=True,
                    type="primary",
                )

        with col_d2:
            if "master_csv" in st.session_state:
                st.download_button(
                    label="📥 Master CSV",
                    data=st.session_state["master_csv"],
                    file_name="master_timetable.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

        with col_d3:
            if "class_wise_csv" in st.session_state:
                st.download_button(
                    label="📥 Class-wise CSV",
                    data=st.session_state["class_wise_csv"],
                    file_name="class_wise_timetables.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

        with col_d4:
            if "lecturer_wise_csv" in st.session_state:
                st.download_button(
                    label="📥 Lecturer-wise CSV",
                    data=st.session_state["lecturer_wise_csv"],
                    file_name="lecturer_wise_timetables.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

        st.markdown("")

        # Tabs for different timetable views
        tab1, tab2, tab3 = st.tabs([
            "📊 Master Timetable",
            "👥 Class-wise Timetables",
            "👨‍🏫 Lecturer-wise Timetables"
        ])

        with tab1:
            if "master_df" in st.session_state:
                df = st.session_state["master_df"]
                st.dataframe(df, use_container_width=True, height=400)

                # Summary statistics
                col_stat1, col_stat2, col_stat3 = st.columns(3)

                with col_stat1:
                    st.metric("Total Slots", len(df))

                with col_stat2:
                    if "Day" in df.columns:
                        st.metric("Days Covered", df["Day"].nunique())

                with col_stat3:
                    if "Subject" in df.columns:
                        st.metric("Subjects", df["Subject"].nunique())

        with tab2:
            if "class_wise_df" in st.session_state:
                df = st.session_state["class_wise_df"]
                st.dataframe(df, use_container_width=True, height=400)

                if "Class" in df.columns:
                    st.info(f"Classes included: {', '.join(df['Class'].unique())}")

        with tab3:
            if "lecturer_wise_df" in st.session_state:
                df = st.session_state["lecturer_wise_df"]
                st.dataframe(df, use_container_width=True, height=400)

                if "Lecturer" in df.columns:
                    st.info(f"Lecturers included: {', '.join(df['Lecturer'].unique())}")

        # Clear button
        if st.button("🗑️ Clear Results", use_container_width=False):
            for key in ["generated", "generated_zip", "master_csv", "master_df",
                       "class_wise_csv", "class_wise_df", "lecturer_wise_csv", "lecturer_wise_df"]:
                st.session_state.pop(key, None)
            st.rerun()

    # Footer
    st.markdown("---")
    st.markdown(
        """
        <div style='text-align: center; color: gray;'>
        Powered by Google Gemini via LangChain | Built with FastAPI & Streamlit
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
