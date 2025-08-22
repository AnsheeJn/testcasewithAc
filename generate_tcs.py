import os
import io
from PIL import Image
import google.generativeai as genai
import mimetypes
import streamlit as st
import base64 # Import base64 for image conversion

# Configure the Gemini API with your API key
try:
    genai.configure(api_key=os.environ["GEMINI_API_KEY"])
except KeyError:
    st.error("Error: GEMINI_API_KEY environment variable not set.")
    st.error("Please set it in your Streamlit Cloud secrets or as an environment variable locally.")
    st.stop() # Stop the app if API key is missing

def generate_test_cases(design_text=None, image_file_bytes=None, image_mime_type=None):
    """
    Analyzes design information (text and/or image) and generates manual and automated test cases.

    Args:
        design_text (str, optional): A text description or acceptance criteria of the design.
        image_file_bytes (bytes, optional): Bytes of the image file.
        image_mime_type (str, optional): MIME type of the image file (e.g., 'image/png').

    Returns:
        str: Generated test cases in markdown format, or an error message.
    """
    
    parts = []
    prompt_text = "You are a professional QA engineer. Your task is to analyze the provided design information and generate relevant regression test cases."

    if design_text:
        prompt_text += f"\n\nDesign Description/Acceptance Criteria:\n{design_text}\n"

    if image_file_bytes and image_mime_type:
        try:
            # Convert bytes to base64 string for inline_data
            base64_image = base64.b64encode(image_file_bytes).decode('utf-8')
            
            parts.append({
                "inline_data": { # Corrected key from "inlineData" to "inline_data"
                    "mime_type": image_mime_type, # Corrected key from "mimeType" to "mime_type"
                    "data": base64_image
                }
            })
            prompt_text += f"\n\nAnalyze the attached image mockup."
        except Exception as e:
            return f"Error processing image: {e}"

    # Using a raw string (r"") to handle backslashes correctly in the prompt
    prompt_text += r"""
    
Based on the provided design information (text description, and/or visual information from the image mockup), perform the following tasks:

1.  **Generate a complete set of manual regression test cases.** These test cases must be exhaustive, covering all functional, visual, and performance aspects of the page/feature.

    **CRITICAL INSTRUCTION FOR OUTPUT FORMAT (MANUAL):**
    - Do not use any HTML tags like <br> or <div>.
    - Use plain text only.
    - Each test case must start with a new line and follow this structure precisely:

    **Test Case Title:** <A clear and concise title>
    **Preconditions:** <Any conditions needed to start the test>
    **Steps:**
    1. <First step>
    2. <Second step>
    ...
    **Expected Result:** <The expected outcome>

2.  **Generate a complete set of automated test cases.** Write these in Playwright Python code. Ensure the code is robust, covers all key functionalities, and uses reliable element locators. Assume all necessary Playwright setup (e.g., browser launch, page creation) is handled externally for the test script. Focus only on the test steps.

    **CRITICAL INSTRUCTION FOR OUTPUT FORMAT (AUTOMATED):**
    - The automated test cases should be valid Python code within a single markdown code block (\`\`\`python ... \`\`\`).
    - Use clear and descriptive variable names.
    - Include comments for complex logic.
    - Focus on test logic, not full setup. Example:
    \`\`\`python
    # Example: Automated test for a login button
    from playwright.sync_api import Page, expect

    def test_login(page: Page):
        page.goto("https://example.com/login")
        page.fill("#username", "testuser")
        page.fill("#password", "password123")
        page.click("button[type='submit']")
        page.wait_for_selector("#dashboard")
        expect(page.locator("body")).to_contain_text("Welcome")
    \`\`\`

3.  Format the output clearly with markdown headings for "Manual Regression Test Cases" and "Automated Regression Test Cases".
"""
    
    # Add the main prompt text as the first part in the content list
    # If there are image parts, they will follow this text part.
    full_content = [{"text": prompt_text}] + parts

    try:
        model = genai.GenerativeModel('gemini-2.5-flash-preview-05-20')
        response = model.generate_content(full_content)
        return response.text
    except Exception as e:
        return f"An error occurred while generating test cases: {e}"

# --- Streamlit UI ---
st.set_page_config(page_title="AI Test Case Generator", layout="wide")

st.title("AI Test Case Generator 🤖🧪")

st.markdown(
    """
    Provide a **text description** of your design/acceptance criteria, or upload an **image mockup** (Figma, screenshot, etc.), 
    and this AI agent will generate comprehensive manual and automated (Playwright Python) test cases.
    """
)

# Text input for design description
design_text_input = st.text_area(
    "1. Enter Design Description / Acceptance Criteria:",
    placeholder="e.g., 'The user registration form should have fields for name, email, password, and a 'Sign Up' button. All fields are mandatory.'",
    height=150
)

# File uploader for design mockup image
uploaded_file = st.file_uploader(
    "2. Upload Design Mockup (Optional - JPG, PNG, WEBP):",
    type=["jpg", "jpeg", "png", "webp"]
)

if st.button("Generate Test Cases", help="Click to generate test cases based on your input."):
    if not design_text_input and not uploaded_file:
        st.warning("Please provide either a text description or upload an image mockup to generate test cases.")
    else:
        with st.spinner("Analyzing design and generating test cases... This may take a moment."):
            image_bytes = None
            image_mime_type = None
            
            if uploaded_file:
                image_bytes = uploaded_file.getvalue()
                image_mime_type = uploaded_file.type
            
            generated_tcs = generate_test_cases(
                design_text=design_text_input,
                image_file_bytes=image_bytes,
                image_mime_type=image_mime_type
            )

            if "Error:" in generated_tcs:
                st.error(generated_tcs)
            else:
                st.success("Test Cases Generated Successfully! 🎉")
                st.markdown("---")
                st.markdown("### Generated Test Cases")
                st.markdown(generated_tcs) # Display as markdown to render headings and code blocks

                # Add a download button
                st.markdown("---")
                st.download_button(
                    label="Download Test Cases as Markdown",
                    data=generated_tcs.encode("utf-8"),
                    file_name="generated_test_cases.md",
                    mime="text/markdown",
                    help="Click to download the generated test cases as a markdown file."
                )

st.markdown("---")
st.caption("Powered by Google Gemini AI")
