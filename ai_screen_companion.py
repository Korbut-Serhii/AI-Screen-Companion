#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI Screen Companion - An AI companion that observes your screen
The program periodically captures the screen, analyzes it via the Groq API,
and holds conversations with the user based on what it sees.
"""

import tkinter as tk
from tkinter import scrolledtext, messagebox
import threading
import time
from PIL import ImageGrab, Image
import base64
from io import BytesIO
import os
from datetime import datetime
import random

# Groq API dependency
try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False
    print("⚠️ The 'groq' library is not installed. Run: pip install groq")


class AIScreenCompanion:
    def __init__(self, root):
        self.root = root
        self.root.title("🤖 AI Screen Companion")
        self.root.geometry("500x800")
        self.root.configure(bg='#1e1e1e')

        # State variables
        self.api_key = ""
        self.is_monitoring = False
        self.groq_client = None
        self.conversation_history = []
        self.screenshot_interval = 30  # Seconds between screenshots
        self.last_screenshot_time = 0
        self.message_probability = 0.4  # Probability of sending a message after analysis
        self.screen_history = []  # History of what was on screen

        # Build the UI
        self.create_widgets()

    def create_widgets(self):
        """Build all UI elements"""

        # Header bar
        header_frame = tk.Frame(self.root, bg='#2d2d2d', height=60)
        header_frame.pack(fill=tk.X, padx=10, pady=(10, 0))
        header_frame.pack_propagate(False)

        title_label = tk.Label(
            header_frame,
            text="🤖 AI Screen Companion",
            font=('Segoe UI', 16, 'bold'),
            bg='#2d2d2d',
            fg='#00d4ff'
        )
        title_label.pack(pady=10)

        # Settings panel
        settings_frame = tk.Frame(self.root, bg='#2d2d2d')
        settings_frame.pack(fill=tk.X, padx=10, pady=10)

        # API Key input
        api_frame = tk.Frame(settings_frame, bg='#2d2d2d')
        api_frame.pack(fill=tk.X, pady=5)

        tk.Label(
            api_frame,
            text="Groq API Key:",
            font=('Segoe UI', 10),
            bg='#2d2d2d',
            fg='#ffffff'
        ).pack(side=tk.LEFT, padx=5)

        self.api_entry = tk.Entry(
            api_frame,
            font=('Segoe UI', 9),
            bg='#3d3d3d',
            fg='#ffffff',
            insertbackground='#ffffff',
            relief=tk.FLAT,
            show='*'
        )
        self.api_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        # Interval setting
        interval_frame = tk.Frame(settings_frame, bg='#2d2d2d')
        interval_frame.pack(fill=tk.X, pady=5)

        tk.Label(
            interval_frame,
            text="Interval (sec):",
            font=('Segoe UI', 10),
            bg='#2d2d2d',
            fg='#ffffff'
        ).pack(side=tk.LEFT, padx=5)

        self.interval_var = tk.StringVar(value="30")
        self.interval_entry = tk.Entry(
            interval_frame,
            textvariable=self.interval_var,
            font=('Segoe UI', 9),
            bg='#3d3d3d',
            fg='#ffffff',
            insertbackground='#ffffff',
            relief=tk.FLAT,
            width=10
        )
        self.interval_entry.pack(side=tk.LEFT, padx=5)

        # Start / Stop button
        self.start_button = tk.Button(
            settings_frame,
            text="▶ Start Monitoring",
            command=self.toggle_monitoring,
            font=('Segoe UI', 10, 'bold'),
            bg='#00d4ff',
            fg='#000000',
            relief=tk.FLAT,
            cursor='hand2',
            padx=20,
            pady=8
        )
        self.start_button.pack(pady=10)

        # Status indicator
        self.status_label = tk.Label(
            settings_frame,
            text="⚪ Stopped",
            font=('Segoe UI', 9),
            bg='#2d2d2d',
            fg='#999999'
        )
        self.status_label.pack()

        # Divider
        separator = tk.Frame(self.root, height=2, bg='#3d3d3d')
        separator.pack(fill=tk.X, padx=10, pady=10)

        # Chat section label
        chat_label = tk.Label(
            self.root,
            text="💬 Chat with AI",
            font=('Segoe UI', 12, 'bold'),
            bg='#1e1e1e',
            fg='#ffffff'
        )
        chat_label.pack(pady=(0, 5))

        # Chat display area
        self.chat_display = scrolledtext.ScrolledText(
            self.root,
            font=('Segoe UI', 10),
            bg='#2d2d2d',
            fg='#ffffff',
            relief=tk.FLAT,
            wrap=tk.WORD,
            padx=10,
            pady=10
        )
        self.chat_display.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        self.chat_display.config(state=tk.DISABLED)

        # Color tags for different message types
        self.chat_display.tag_config('ai', foreground='#00d4ff')
        self.chat_display.tag_config('user', foreground='#00ff88')
        self.chat_display.tag_config('system', foreground='#ffaa00')
        self.chat_display.tag_config('timestamp', foreground='#666666')

        # Message input label
        input_label = tk.Label(
            self.root,
            text="✍️ Type a message:",
            font=('Segoe UI', 11, 'bold'),
            bg='#1e1e1e',
            fg='#00d4ff'
        )
        input_label.pack(pady=(5, 5))

        # Input frame with highlighted border
        input_frame = tk.Frame(self.root, bg='#00d4ff', bd=2)
        input_frame.pack(fill=tk.X, padx=10, pady=(0, 10))

        inner_frame = tk.Frame(input_frame, bg='#2d2d2d')
        inner_frame.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)

        self.message_entry = tk.Entry(
            inner_frame,
            font=('Segoe UI', 12),
            bg='#3d3d3d',
            fg='#ffffff',
            insertbackground='#00d4ff',
            relief=tk.FLAT
        )
        self.message_entry.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, ipady=12)
        self.message_entry.bind('<Return>', lambda e: self.send_user_message())
        self.message_entry.insert(0, "Type here...")  # Placeholder text
        self.message_entry.bind(
            '<FocusIn>',
            lambda e: self.message_entry.delete(0, tk.END)
            if self.message_entry.get() == "Type here..." else None
        )

        send_button = tk.Button(
            inner_frame,
            text="📤 Send",
            command=self.send_user_message,
            font=('Segoe UI', 10, 'bold'),
            bg='#00d4ff',
            fg='#000000',
            relief=tk.FLAT,
            cursor='hand2',
            padx=20,
            pady=10
        )
        send_button.pack(side=tk.RIGHT, padx=5)

        # Welcome message
        self.add_message(
            "system",
            "👋 Hey! I'm your AI Screen Companion — I'll watch what you're doing and occasionally chime in. "
            "Enter your Groq API key and click 'Start Monitoring' to begin!"
        )

    def add_message(self, sender, text):
        """Append a message to the chat display"""
        self.chat_display.config(state=tk.NORMAL)

        timestamp = datetime.now().strftime("%H:%M:%S")

        if sender == "ai":
            prefix = "🤖 AI"
            tag = 'ai'
        elif sender == "user":
            prefix = "👤 You"
            tag = 'user'
        else:
            prefix = "⚙️ System"
            tag = 'system'

        self.chat_display.insert(tk.END, f"[{timestamp}] ", 'timestamp')
        self.chat_display.insert(tk.END, f"{prefix}: ", tag)
        self.chat_display.insert(tk.END, f"{text}\n\n")

        self.chat_display.config(state=tk.DISABLED)
        self.chat_display.see(tk.END)

    def remove_typing_indicator(self):
        """Remove the 'Typing...' indicator from the chat display"""
        self.chat_display.config(state=tk.NORMAL)

        content = self.chat_display.get("1.0", tk.END)

        if "💭 Typing..." in content:
            lines = content.split('\n')
            for i in range(len(lines) - 1, -1, -1):
                if "💭 Typing..." in lines[i]:
                    line_num = i + 1  # tkinter line numbers are 1-based
                    self.chat_display.delete(f"{line_num}.0", f"{line_num+2}.0")
                    break

        self.chat_display.config(state=tk.DISABLED)

    def toggle_monitoring(self):
        """Start or stop the screen monitoring loop"""
        if not self.is_monitoring:
            # --- Start monitoring ---
            api_key = self.api_entry.get().strip()
            if not api_key:
                messagebox.showwarning("Error", "Please enter your Groq API key!")
                return

            if not GROQ_AVAILABLE:
                messagebox.showerror(
                    "Error",
                    "The 'groq' library is not installed!\nRun: pip install groq"
                )
                return

            try:
                self.screenshot_interval = int(self.interval_var.get())
                if self.screenshot_interval < 5:
                    raise ValueError("Minimum interval is 5 seconds")
            except ValueError as e:
                messagebox.showwarning("Error", f"Invalid interval: {e}")
                return

            self.api_key = api_key
            self.groq_client = Groq(api_key=self.api_key)
            self.is_monitoring = True

            self.start_button.config(text="⏸ Stop Monitoring", bg='#ff4444')
            self.status_label.config(text="🟢 Active", fg='#00ff88')
            self.add_message(
                "system",
                "✅ Alright, I'm watching! I'll peek at your screen periodically and say something "
                "if I spot anything interesting. Feel free to message me anytime! 😊"
            )

            # Start the background monitoring thread
            monitor_thread = threading.Thread(target=self.monitoring_loop, daemon=True)
            monitor_thread.start()

        else:
            # --- Stop monitoring ---
            self.is_monitoring = False
            self.start_button.config(text="▶ Start Monitoring", bg='#00d4ff')
            self.status_label.config(text="⚪ Stopped", fg='#999999')
            self.add_message("system", "⏸ Monitoring stopped.")

    def monitoring_loop(self):
        """Main background loop that triggers periodic screen analysis"""
        while self.is_monitoring:
            current_time = time.time()

            if current_time - self.last_screenshot_time >= self.screenshot_interval:
                try:
                    self.analyze_screen()
                    self.last_screenshot_time = current_time
                except Exception as e:
                    print(f"Error during screen analysis: {e}")
                    self.add_message("system", f"⚠️ Error: {str(e)}")

            time.sleep(1)

    def capture_screenshot(self):
        """Capture a screenshot and return it as a base64-encoded JPEG string"""
        screenshot = ImageGrab.grab()
        # Resize to reduce token consumption
        screenshot.thumbnail((1024, 576), Image.Resampling.LANCZOS)

        buffered = BytesIO()
        screenshot.save(buffered, format="JPEG", quality=75)
        img_str = base64.b64encode(buffered.getvalue()).decode()

        return img_str

    def is_garbage(self, text):
        """Detect hallucinated or garbage responses from the model"""
        if not text or len(text) < 5:
            return True

        # Measure ratio of normal characters (Cyrillic, Latin, digits, punctuation)
        normal_chars = sum(
            1 for c in text
            if c.isalpha() and (
                '\u0400' <= c <= '\u04FF' or  # Cyrillic
                'a' <= c.lower() <= 'z'        # Latin
            )
        )
        total_chars = max(len(text.replace(' ', '')), 1)
        normal_ratio = normal_chars / total_chars

        # Count unusual Unicode characters (Thai, Arabic, Korean, etc.)
        weird_chars = sum(
            1 for c in text
            if ord(c) > 0x0500 and c not in '😊😄🤔💡🔍📝✅❌⚠️👋🤖'
        )
        weird_ratio = weird_chars / max(len(text), 1)

        # Detect repetition loops (common hallucination pattern)
        words = text.split()
        if len(words) > 3:
            unique_ratio = len(set(words)) / len(words)
            if unique_ratio < 0.4:  # More than 60% of words are duplicates
                return True

        return weird_ratio > 0.15 or normal_ratio < 0.4

    def analyze_screen(self):
        """Capture and analyze the screen via the Groq API"""
        try:
            screenshot_b64 = self.capture_screenshot()

            system_prompt = """You are a friendly AI companion sitting next to the user and watching their screen.

IMPORTANT RULES:
- Be casual and direct — talk to the user like a friend
- Use natural openers: "Oh, I see you're...", "Hey, looks like...", "I notice...", "Oh, is that..."
- Be specific — mention actual code, program names, website content, file names
- Keep it short: 1–3 sentences max
- Emojis are fine occasionally 😊

Good examples:
✅ "Oh, writing Python! You might want a list comprehension there?"
✅ "Looks like JavaScript — what are you building?"
✅ "Hey, spotted an issue on line 15 — looks like an extra bracket"
✅ "Reading about AI in your browser?"

Bad examples:
❌ "It appears the user is working with code"
❌ "I see work is being done on a project"
❌ Vague or overly formal language

If there's nothing interesting to say, stay silent — respond with just "SKIP"."""

            context_messages = "\n".join(
                [f"{msg['role']}: {msg['content']}" for msg in self.conversation_history[-3:]]
            )

            screen_context = ""
            if self.screen_history:
                screen_context = "\n\nWhat was on screen previously:\n" + "\n".join(self.screen_history[-2:])

            user_prompt = f"""Take a look at my screen right now!

Our recent messages:
{context_messages if context_messages else "(This is the first time you're looking at my screen)"}
{screen_context}

ANALYZE IN DETAIL:
- What application is open? What's in it specifically?
- If it's code — what language? What does it do? Any errors?
- If it's a browser — what am I reading? Which site?
- What changed since last time?
- READ THE ACTUAL TEXT on screen — don't just say "I see a screen"!

Write 1–3 casual sentences. If there's nothing notable or it's the same as before, respond with just "SKIP"."""

            response = self.groq_client.chat.completions.create(
                model="meta-llama/llama-4-scout-17b-16e-instruct",  # Vision-capable model
                messages=[
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": user_prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{screenshot_b64}"
                                }
                            }
                        ]
                    }
                ],
                temperature=0.8,
                max_tokens=150
            )

            ai_response = response.choices[0].message.content.strip()

            # Filter out garbage / hallucinated responses
            if self.is_garbage(ai_response):
                print(f"[Garbage response filtered]: {ai_response[:80]}...")
                return

            # If the model decided to stay silent, respect that
            if "SKIP" in ai_response.upper() or len(ai_response) < 10:
                print(f"[AI chose to stay silent]: {ai_response}")
            else:
                # Store a brief record of what was on screen
                timestamp = datetime.now().strftime("%H:%M")
                self.screen_history.append(f"[{timestamp}] {ai_response}")
                if len(self.screen_history) > 5:
                    self.screen_history.pop(0)

                self.conversation_history.append({"role": "assistant", "content": ai_response})
                self.add_message("ai", ai_response)

        except Exception as e:
            error_msg = str(e)
            print(f"API error: {error_msg}")
            if "rate_limit" in error_msg.lower():
                self.add_message("system", "⚠️ API rate limit reached. Please wait a moment.")
            elif "api_key" in error_msg.lower():
                self.add_message("system", "⚠️ API key issue. Please verify your key.")

    def send_user_message(self):
        """Handle a message typed by the user"""
        message = self.message_entry.get().strip()
        if not message or message == "Type here...":
            return

        if not self.groq_client:
            self.add_message(
                "system",
                "⚠️ Please enter your API key and click 'Start Monitoring' first!"
            )
            return

        self.add_message("user", message)
        self.message_entry.delete(0, tk.END)

        # Add to conversation history
        self.conversation_history.append({"role": "user", "content": message})

        # Reset auto-screenshot timer to avoid interrupting the conversation
        self.last_screenshot_time = time.time()

        # Show typing indicator
        self.add_message("system", "💭 Typing...")

        # Get AI response in a background thread
        threading.Thread(
            target=self.get_text_response,
            args=(message,),
            daemon=True
        ).start()

    def get_text_response(self, user_message):
        """Fetch an AI response, silently capturing the screen for context"""
        try:
            # Silently capture a screenshot for context — not to comment on it
            screenshot_b64 = None
            try:
                screenshot_b64 = self.capture_screenshot()
            except Exception:
                pass  # Proceed without a screenshot if capture fails

            system_prompt = """You are a friendly AI companion. Be casual, direct, talk to the user like a friend. Use emojis occasionally.

IMPORTANT: You are given a screenshot of the screen — use it ONLY as silent context to understand what the user might be referring to.
Do NOT comment on the screenshot itself — just answer the user's message,
while naturally incorporating what you see on screen if it's relevant.

Example: if the user says "what do you think of this?" and there's a product on Amazon on screen — respond about that product.
Or if they say "help me figure this out" and there's code on screen — help with that code."""

            # Build message history
            history_messages = []
            for msg in self.conversation_history[-12:]:
                history_messages.append({"role": msg["role"], "content": msg["content"]})

            # Build the API request — with or without the screenshot
            if screenshot_b64:
                user_content = [
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{screenshot_b64}"}
                    },
                    {
                        "type": "text",
                        "text": (
                            "[This is a screenshot of my screen right now — "
                            "use it as context only, do not comment on it]\n\n"
                            f"My message: {user_message}"
                        )
                    }
                ]
                model = "meta-llama/llama-4-scout-17b-16e-instruct"
                messages = [{"role": "system", "content": system_prompt}]
                for msg in history_messages[:-1]:  # All except the last (already in user_content)
                    messages.append({"role": msg["role"], "content": msg["content"]})
                messages.append({"role": "user", "content": user_content})
            else:
                model = "llama-3.3-70b-versatile"
                messages = [{"role": "system", "content": system_prompt}] + history_messages

            response = self.groq_client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=0.7,
                max_tokens=250
            )

            ai_response = response.choices[0].message.content.strip()

            # If the vision model returns garbage, retry with a text-only model
            if self.is_garbage(ai_response):
                print(f"[Garbage in dialogue, retrying without image]: {ai_response[:80]}")
                fallback_messages = (
                    [{"role": "system", "content": system_prompt}] + history_messages
                )
                response = self.groq_client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=fallback_messages,
                    temperature=0.7,
                    max_tokens=250
                )
                ai_response = response.choices[0].message.content.strip()

            self.conversation_history.append({"role": "assistant", "content": ai_response})

            # Remove the typing indicator and display the response
            self.remove_typing_indicator()
            self.add_message("ai", ai_response)

        except Exception as e:
            print(f"Error fetching response: {e}")
            self.remove_typing_indicator()
            self.add_message("system", f"⚠️ Error: {str(e)}")


def main():
    """Application entry point"""
    if not GROQ_AVAILABLE:
        print("❌ Error: the 'groq' library is not installed!")
        print("📦 Install it with: pip install groq")
        print("📦 Also required:   pip install pillow")
        return

    root = tk.Tk()
    app = AIScreenCompanion(root)

    # Center the window on screen
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')

    root.mainloop()


if __name__ == "__main__":
    main()
