# honmitsu. — Discover Your Next Read

[日本語](README.md) | **English**

![Python](https://img.shields.io/badge/Python-3.15.0-3776AB)
![Flet](https://img.shields.io/badge/Flet-1.1.4-7952B3)
![Version](https://img.shields.io/badge/Version-1.0.0-8C927A)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D4)

honmitsu. is a book discovery app that helps readers find their next read based on their interests, preferences, and mood.

> The current application interface and book catalog are available in Japanese.

## 1. Project Overview

Finding your next book isn't always easy.

- You may not know where to start.
- Researching books that suit your interests can be time-consuming.
- Popularity rankings don't always reflect your personal preferences.

honmitsu. was created to address these challenges by helping readers discover books that match their interests, reading goals, and current mood.

I developed this application as a midterm project during my vocational training in Python and AI.

## 2. Screenshots

### Home Screen

![Home screen](docs/screenshots/home.png)

### Book Search and Genre Browsing

| Search Books                           | Browse by Genre                      |
| -------------------------------------- | ------------------------------------ |
| ![Search](docs/screenshots/search.png) | ![Genre](docs/screenshots/genre.png) |

### Explore by Mood

Discover books across different genres based on how you're feeling. Each book's details include an explanation of why it matches your selected mood.

| Explore by Mood                    | Reason for Recommendation                            |
| ---------------------------------- | ---------------------------------------------------- |
| ![Mood](docs/screenshots/mood.png) | ![Book details](docs/screenshots/mood-book-info.png) |

### Book Recommendation Quiz

Answer five questions about your reading preferences, including genre, subgenre, interests, publication period, and additional preferences.

| Q3: Interest Tags                             | Q5: Additional Preferences                    |
| --------------------------------------------- | --------------------------------------------- |
| ![Q3](docs/screenshots/recommendation-q3.png) | ![Q5](docs/screenshots/recommendation-q5.png) |

### Recommendation Results

![Recommendation results](docs/screenshots/recommendation-result.png)

### Additional Screens

- [Book details from search results](docs/screenshots/search-book-info.png)
- [Book details from genre browsing](docs/screenshots/genre-book-info.png)
- [About honmitsu.](docs/screenshots/about.png)

## 3. Key Features

| Feature                   | Description                                                        |
| ------------------------- | ------------------------------------------------------------------ |
| Book Search               | Find books by title, author, or keyword                            |
| Explore by Mood           | Discover books that match your current mood                        |
| Browse by Genre           | Explore books organized by genre                                   |
| Recommendation Quiz       | Get personalized book recommendations through a five-question quiz |
| Book Details              | View book information, summaries, covers, and other details        |
| Reason for Recommendation | See why a book matches your selected preferences                   |

## 4. Project Scope

The application features a curated catalog of 120 books across six genres, with 20 books in each category:

- Fiction
- Manga
- Psychology
- Business and Economics
- General Knowledge
- Learning and Skills

Given the limited development timeframe, I prioritized building and validating the recommendation system over expanding the size of the catalog.

## 5. Technology Stack

| Technology         | Purpose                                              |
| ------------------ | ---------------------------------------------------- |
| Python 3.15.0      | Application logic                                    |
| Flet 1.1.4         | User interface and navigation                        |
| JSON               | Book catalog, classification, and configuration data |
| External Book APIs | Book data collection during development              |
| Git / GitHub       | Version control                                      |
| Visual Studio Code | Development environment                              |

### Why I Chose These Technologies

**Flet**

I chose Flet because it allowed me to build a custom user interface in Python within the project's limited timeframe.

**JSON**

With an initial catalog of 120 books, JSON was a practical alternative to a database. Storing book data locally also minimizes the need for external API calls at runtime.

## 6. System Architecture

### During Development

    External APIs and Public Sources
                  ↓
    Data Collection and Verification
                  ↓
         Book Classification
                  ↓
            JSON Storage

### At Runtime

    User
      ↕
    Flet (User Interface and Interaction)
      ↕
    Python (Search, Classification, and Recommendations)
      ↕
    JSON (Catalog and Configuration)

Book information is loaded from local JSON files, while book covers are displayed using external image URLs.

## 7. Recommendation Algorithm

The recommendation quiz uses a **lexicographic ranking** approach to prioritize books according to the user's preferences.

The recommendation process follows five steps:

1. Filter books by genre.
2. Narrow down the candidates by subgenre.
3. Compare the number of matching interest tags.
4. Evaluate publication period preferences.
5. Apply additional preferences to break ties.

The number of matching tags takes priority, followed by publication period preferences.

Reasons for recommendation are generated using predefined text templates based on the user's selections and relevant book tags.

No generative AI API is used at runtime.

## 8. Development Highlights

Key areas of focus during development included:

- Verifying book information and its sources
- Organizing books by genre, subgenre, and interest tags
- Designing the priority rules for book recommendations
- Separating recommendation logic from the user interface
- Rebuilding the UI while preserving existing application logic
- Providing clear reasons for recommendation
- Testing and validating application functionality

### Development Documentation

- [Development History](docs/DEVELOPMENT_HISTORY.md)
- [Final Project Specification](docs/PROJECT_SPECIFICATION.md)
- [Approved Requirements](docs/APPROVED_REQUIREMENTS.md)
- [Catalog Validation Report](docs/catalog_validation_report.json)
- [Changelog](CHANGELOG.md)

The requirements document and catalog validation report reflect decisions and findings recorded during development.

Development documentation is primarily written in Japanese.

## 9. My Contributions and AI-Assisted Development

I used AI development tools to support the development process.

My primary responsibilities included:

- Defining the project concept and objectives
- Establishing requirements and designing features
- Determining recommendation criteria and priorities
- Setting the visual direction of the user interface
- Establishing book selection criteria and verifying book data
- Managing development progress
- Testing application functionality
- Evaluating results and deciding on improvements

AI assistance was used for code generation, code revisions, technical research, and test creation.

## 10. Getting Started

### Tested Environment

- Windows
- Python 3.15.0
- Flet 1.1.4

### Clone the Repository

```powershell
git clone https://github.com/mariekitada/honmitsu..git honmitsu
cd honmitsu
```

### Create a Virtual Environment

```powershell
python -m venv .venv
```

### Install Dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Launch the Application

```powershell
.\.venv\Scripts\python.exe app_final.py
```

## 11. Project Structure

```text
honmitsu/
├── app_final.py
├── data/
│   ├── books_final.json
│   ├── cover_dimensions.json
│   ├── genre_master.json
│   ├── mood_assignments.json
│   └── q4_approved.json
├── services/
│   ├── __init__.py
│   ├── book_service.py
│   ├── book_detail_service.py
│   ├── genre_service.py
│   ├── mood_service.py
│   ├── search_service.py
│   ├── diagnosis_controller.py
│   ├── diagnosis_session.py
│   ├── diagnosis_v16.py
│   └── reason_service.py
├── docs/
│   ├── screenshots/
│   ├── APPROVED_REQUIREMENTS.md
│   ├── DEVELOPMENT_HISTORY.md
│   ├── PROJECT_SPECIFICATION.md
│   └── catalog_validation_report.json
├── .gitignore
├── CHANGELOG.md
├── requirements.txt
├── THIRD_PARTY_NOTICES.txt
├── README.md
└── README_EN.md
```

### Data Files

| File                  | Purpose                                                        |
| --------------------- | -------------------------------------------------------------- |
| books_final.json      | Catalog containing information on 120 books                    |
| cover_dimensions.json | Book cover dimensions and aspect ratios                        |
| genre_master.json     | Genre and subgenre configuration                               |
| mood_assignments.json | Associations between books and moods                           |
| q4_approved.json      | Publication period preferences used in the recommendation quiz |

## 12. Roadmap

Potential improvements for future releases include:

- Browser support and public web deployment
- Migration from JSON to SQLite
- Improved book data management
- Favorites and reading history
- Exploring Django and PostgreSQL for a web-based version
- Refining tag classification criteria and granularity, particularly for overlapping concepts such as learning and learning methods
- Tag normalization and improved recommendation accuracy
- Japanese and English language support
- Expanded test coverage

These features and improvements are under consideration for future releases and are not part of v1.0.0.

## 13. Disclaimer and Credits

- Book information reflects the data available at the time of collection and verification.
- An internet connection is required to display book covers.
- Book cover availability depends on external image providers.
- Users generally do not need to collect additional book data or configure API keys.
- Rights to book covers and related materials belong to their respective rights holders.

For more information about the technologies, third-party resources, and data sources used in this project, please refer to [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt).

## 14. Developer

**Marie Kitada**

Initial version: v1.0.0
Development period: December 2026
