# Graphy LitCoder Automation (Quiz Simulator)

## Overview
Graphy LitCoder Automation is a standalone Python tool designed to automate the process of navigating and taking courses on the LitCoder platform (hosted on Graphy). 

This tool completely bypasses the need for manual interaction by launching a background Google Chrome session with your existing profile. It systematically scans for incomplete articles and quizzes, parses the questions, and uses the **Groq API** with the `llama-3.3-70b-versatile` model to logically deduce the correct answer.

## Key Features
- **Headless/Background Execution**: Unobtrusively runs a separate Chrome instance.
- **Auto-Navigation**: Automatically identifies unread articles and un-attempted quizzes. 
- **LLM-Powered Reasoning**: Feeds multiple-choice questions into Llama-3.3-70b via the Groq API to determine the correct logical answer.
- **State Management**: Accurately navigates through the Graphy UI and accurately processes "Save", "Save & Next", and "Submit" flows.

## How to Use
1. Clone the repository.
2. Install dependencies: `pip install -r requirements.txt` (or pipenv/poetry equivalent).
3. Ensure you have an active Google Chrome profile logged into LitCoder.
4. Set up your `.env` file with your `GROQ_API_KEY`.
5. Run the script with the URL of the course you wish to automate:
   ```bash
   python quiz_solver.py "https://litcoder.graphy.com/s/courses/YOUR_COURSE_ID/take"
   ```

**Disclaimer**: This project is for educational purposes only. Do not use this tool to violate the Terms of Service of any platform.