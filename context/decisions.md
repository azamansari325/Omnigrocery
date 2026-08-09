# 💡 Architectural & Engineering Decisions

* **Decision 1: Backend-First Strategy**
  * *Context:* Choosing whether to start with Flutter UI or FastAPI API.
  * *Rationale:* Building backend & database first ensures schema stability for ML predictions without requiring temporary mock UI data.

* **Decision 2: Space-Free Android SDK Location**
  * *Context:* Build failure potential due to user directory space (`Jazib Sameed`).
  * *Rationale:* Relocated Android SDK to `C:\src\Android\sdk` and configured `flutter config --android-sdk` to guarantee NDK/Gradle compilation stability.

* **Decision 3: Pydantic Schema Separation**
  * *Context:* Managing data transfer objects vs database entities.
  * *Rationale:* Created separate schemas (`UserCreate`, `UserResponse`) with `from_attributes = True` to enforce output sanitization and prevent sensitive data leaks (e.g., passwords).