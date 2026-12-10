# 🌍 Polyglot AI – Language Translation Tool

**Polyglot AI** is an AI-powered language translation web application developed as part of the **CodeAlpha Artificial Intelligence Internship – Task 1**.

The application allows users to translate text from one language to another through a simple, modern, and user-friendly interface. It aims to make communication easier by breaking language barriers.

## ✨ Features

- 🌐 Translate text between multiple languages.
- 🔄 Select source and target languages.
- 🤖 AI-powered translation integration.
- 📋 Copy translated text with one click.
- 🔊 Text-to-speech functionality.
- ⚡ Fast and easy translation experience.
- 🎨 Modern and responsive user interface.
- 📱 Mobile-friendly design.
- 📝 Supports text input up to 5,000 characters.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Next.js | Frontend and application framework |
| React.js | UI development |
| TypeScript | Type-safe development |
| Tailwind CSS | Responsive styling |
| Node.js | Backend API functionality |
| Translation API | Language translation |
| Web Speech API | Text-to-speech functionality |

## 📂 Project Structure

```text
Polyglot-AI/
│
├── src/
│   └── app/
│       ├── api/
│       │   └── translate/
│       │       └── route.ts
│       │
│       ├── layout.tsx
│       ├── page.tsx
│       └── globals.css
│
├── public/
│
├── components/
│
├── package.json
├── tsconfig.json
├── next.config.mjs
├── postcss.config.mjs
├── .env.example
└── README.md
```

*Note: Adjust the folder structure above to match your actual repository.*

## 🚀 Getting Started

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

### 2. Open the Project

```bash
cd polyglot-ai
```

### 3. Install Dependencies

```bash
npm install
```

### 4. Configure Environment Variables

Create a `.env.local` file in the root directory and add the required API configuration.

```env
TRANSLATION_API_KEY=your_api_key
```

Use the environment variable names required by your actual API integration. Never upload real API keys to GitHub.

### 5. Run the Development Server

```bash
npm run dev
```

### 6. Open in Browser

```text
http://localhost:3000
```

## ⚙️ How It Works

1. The user enters text into the input area.
2. The user selects the source language.
3. The user selects the target language.
4. The application sends the text to the translation API.
5. The API processes the request and returns the translated text.
6. The translated result appears on the screen.
7. Users can copy or listen to the translated text.

## 🎯 Project Objective

The main objective of Polyglot AI is to develop an easy-to-use language translation application that helps people communicate across different languages using Artificial Intelligence and modern web technologies.

## 🔮 Future Improvements

- Real-time voice translation.
- Image-to-text translation.
- Conversation translation mode.
- Offline translation support.
- More regional Indian languages.
- AI-powered grammar correction.

## 👨‍💻 Developer

**Chaitanya Anasane**

AI Intern – CodeAlpha

GitHub: [@chaitanyaanasane6-sys](https://github.com/chaitanyaanasane6-sys)

## 📜 Acknowledgement

This project was developed as part of the **CodeAlpha Artificial Intelligence Internship Program – Task 1**.

The project helped me gain practical experience in API integration, frontend development, AI-based applications, and building user-friendly web solutions.

---

⭐ If you like this project, consider giving it a star!
