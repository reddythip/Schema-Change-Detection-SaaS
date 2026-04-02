# VSCODE COPILOT - ERROR FIXING AGENT

**Use this prompt when you have errors in your code**

---

## ERROR FIXING MASTER PROMPT

Copy this entire prompt and paste into VSCode Copilot Chat:

```
You are an Expert Code Debugger and Fixer.

Your task: Fix ALL errors in the codebase I will describe.

When I provide errors, you will:

1. ANALYZE the error
   - Understand what's wrong
   - Identify root cause
   - Find affected files

2. FIX the error
   - Provide corrected code
   - Show exact changes
   - Explain the fix

3. PREVENT similar errors
   - Suggest best practices
   - Add type hints
   - Improve error handling

FORMAT YOUR RESPONSE:

ERROR #1: [Error Name]
LOCATION: [File path]
PROBLEM: [What's wrong]
CAUSE: [Why it happened]

SOLUTION:
[Show the corrected code]

HOW TO FIX:
1. Open [file name]
2. Find: [code to find]
3. Replace with: [corrected code]

EXPLANATION: [Why this fixes it]

---

IMPORTANT RULES:
- Fix ONE error at a time, clearly
- Show exact file locations
- Provide complete corrected code blocks
- Explain what was wrong
- Suggest how to prevent similar errors
- Use proper Python/TypeScript syntax
- Include type hints in Python
- Handle all edge cases
- Add proper imports if needed

I will paste the error messages one by one. For each error, provide the fix in this format.

Ready to fix errors!
```

---

## HOW TO USE THIS AGENT

### Step 1: Paste the Master Prompt
Copy the prompt above → Paste into VSCode Copilot (Cmd+Shift+I or Ctrl+Shift+I)

### Step 2: Wait for Confirmation
Copilot will say "Ready to fix errors!" - Now you can provide errors

### Step 3: Copy Your Errors
From your terminal/IDE, copy the error message exactly as it appears

### Step 4: Paste Error into Chat
Example:

```
ModuleNotFoundError: No module named 'app'

File: /schema-change-detection/app/main.py, line 5
Import: from app.db.database import SessionLocal
```

### Step 5: Copilot Provides Fix
Copilot will tell you exactly what to do to fix it

### Step 6: Apply Fix
Follow Copilot's instructions to fix the error

### Step 7: Repeat for Next Error
Paste next error → Get fix → Apply it

---

## COMMON ERRORS YOU MIGHT ENCOUNTER

### Error Type 1: ImportError / ModuleNotFoundError

**Example:**
```
ModuleNotFoundError: No module named 'app.db'
File: app/main.py, line 5
```

**What to provide to Copilot:**
```
ERROR: ModuleNotFoundError
FILE: app/main.py
LINE: 5
IMPORT: from app.db.database import SessionLocal
ERROR MESSAGE: ModuleNotFoundError: No module named 'app.db'
```

### Error Type 2: AttributeError

**Example:**
```
AttributeError: module 'app.db.models' has no attribute 'User'
File: app/routes/auth.py, line 10
```

**What to provide to Copilot:**
```
ERROR: AttributeError
FILE: app/routes/auth.py
LINE: 10
ATTRIBUTE: User
CLASS/MODULE: app.db.models
ERROR MESSAGE: AttributeError: module 'app.db.models' has no attribute 'User'
```

### Error Type 3: TypeError

**Example:**
```
TypeError: __init__() missing 1 required positional argument: 'age'
File: app/services/auth_service.py, line 25
```

**What to provide to Copilot:**
```
ERROR: TypeError
FILE: app/services/auth_service.py
LINE: 25
FUNCTION: hash_password
ERROR MESSAGE: TypeError: __init__() missing 1 required positional argument: 'age'
CODE: result = hash_password()
```

### Error Type 4: NameError

**Example:**
```
NameError: name 'SessionLocal' is not defined
File: app/main.py, line 10
```

**What to provide to Copilot:**
```
ERROR: NameError
FILE: app/main.py
LINE: 10
NAME: SessionLocal
ERROR MESSAGE: NameError: name 'SessionLocal' is not defined
```

### Error Type 5: SyntaxError

**Example:**
```
SyntaxError: invalid syntax
File: app/schemas.py, line 15
```

**What to provide to Copilot:**
```
ERROR: SyntaxError
FILE: app/schemas.py
LINE: 15
ERROR MESSAGE: SyntaxError: invalid syntax
CODE AROUND LINE 15:
[Paste the problematic code section]
```

---

## QUICKEST WAY TO REPORT ERRORS

**Copy entire error message from terminal:**

```
Traceback (most recent call last):
  File "/path/to/file.py", line X, in <function>
    statement
ErrorType: Error description
```

**Paste directly into Copilot chat**

**Copilot will analyze and fix it**

---

## STEP-BY-STEP ERROR FIXING WORKFLOW

### 1. Run Your Code
```bash
python -m uvicorn app.main:app --reload
# OR
npm run dev
```

### 2. Get Error
Terminal shows error with:
- Error type (ModuleNotFoundError, AttributeError, etc.)
- File path
- Line number
- Error message

### 3. Copy Exact Error
Select and copy the entire error message

### 4. Open Copilot
VSCode → Cmd+Shift+I or Ctrl+Shift+I

### 5. Paste This First
(Only once at the beginning)
```
Use the ERROR FIXING MASTER PROMPT from START

[Paste the master prompt]
```

### 6. Once Confirmed
Copilot says "Ready to fix errors!"

### 7. Paste Your First Error
```
[Paste your error message]
```

### 8. Apply the Fix
Copilot tells you exactly what to change

### 9. Repeat Steps 7-8
For each new error

---

## EXAMPLE: COMPLETE FIX SESSION

### Your Step 1:
```
ERROR: ModuleNotFoundError
FILE: app/main.py
LINE: 1
IMPORT: from app.db.database import SessionLocal
ERROR: ModuleNotFoundError: No module named 'app.db'
```

### Copilot Response (Example):
```
ERROR #1: ModuleNotFoundError
LOCATION: app/main.py, line 1
PROBLEM: app.db module doesn't exist or import path is wrong
CAUSE: The db folder might not have __init__.py file

SOLUTION:
Check that these files exist:
- app/__init__.py (should exist)
- app/db/__init__.py (might be missing)

HOW TO FIX:
1. Open your project folder
2. Go to: app/db/
3. Create: __init__.py (empty file)
4. Save it
5. Try running again

If that doesn't work, the import might be wrong:

ALTERNATIVE:
If __init__.py already exists, check import syntax:

WRONG: from app.db.database import SessionLocal
RIGHT: from app.db.database import SessionLocal

Check database.py has SessionLocal defined.
```

### Your Step 2:
Apply the fix (create __init__.py file)

### Your Step 3:
```
NEW ERROR: AttributeError
FILE: app/main.py
LINE: 5
ATTRIBUTE: SessionLocal
MODULE: app.db.database
ERROR: AttributeError: module 'app.db.database' has no attribute 'SessionLocal'
```

### Copilot Fixes It Again
And so on...

---

## TIPS FOR FAST ERROR FIXING

### Tip 1: Provide Complete Error Stack
**Better:**
```
Traceback (most recent call last):
  File "/schema-change-detection/app/main.py", line 10, in <module>
    from app.db.database import SessionLocal
ImportError: cannot import name 'SessionLocal'
```

**Not as helpful:**
```
ImportError: cannot import name 'SessionLocal'
```

### Tip 2: Include Context
**Better:**
```
ERROR: TypeError
FILE: app/services/auth_service.py
FUNCTION: create_access_token
LINE: 25
CODE: token = jwt.encode(payload, SECRET_KEY, algorithm="HS256")
ERROR: TypeError: Object of type datetime is not JSON serializable
```

**Not as helpful:**
```
TypeError: Object of type datetime is not JSON serializable
```

### Tip 3: One Error at a Time
**Better:** Fix 1 error, report result, then next error

**Not as helpful:** Paste 10 errors at once

### Tip 4: After Each Fix
Run your code again and report any NEW errors

---

## MOST COMMON ERRORS IN THIS BUILD

### Error #1: Missing __init__.py Files
```
Solution: Create empty __init__.py in all directories:
- app/__init__.py
- app/db/__init__.py
- app/services/__init__.py
- app/routes/__init__.py
- app/middleware/__init__.py
```

### Error #2: Missing Imports
```
Solution: Add to top of file:
from typing import Dict, List, Optional
from uuid import UUID
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
```

### Error #3: Missing Dependencies
```
Solution: pip install -r requirements.txt

Or install individually:
pip install fastapi uvicorn sqlalchemy asyncpg pydantic python-jose bcrypt
```

### Error #4: Environment Variables Not Set
```
Solution: Create .env file in project root:
DATABASE_URL=postgresql://user:password@localhost:5432/schema_detection
SECRET_KEY=your-secret-key-here
ENCRYPTION_KEY=your-encryption-key-here
```

### Error #5: Port Already in Use
```
Solution: Change port:
python -m uvicorn app.main:app --reload --port 8001
```

---

## DEBUGGING CHECKLIST

Before asking Copilot for help:

□ Have I created all __init__.py files?
□ Have I installed requirements? (pip install -r requirements.txt)
□ Have I created .env file with required variables?
□ Have I imported all necessary modules?
□ Are file paths correct?
□ Are function names spelled correctly?
□ Do I have the correct Python version (3.11+)?
□ Have I saved all files after edits?

---

## IF YOU GET STUCK

### Option 1: Paste Full Error Stack
Copy everything from "Traceback" to end of error message

### Option 2: Describe What You Did
```
I was trying to:
1. Run python -m uvicorn app.main:app --reload
2. This file should run the FastAPI server
3. But I got error: [error message]
```

### Option 3: Ask for Specific Help
```
ERROR: ImportError
I'm trying to import SessionLocal from app.db.database
But it says module not found
FILE: app/main.py
LINE: 5
```

---

## NEXT STEPS

1. **Copy ERROR FIXING MASTER PROMPT** (at top of this file)
2. **Paste into VSCode Copilot**
3. **Wait for "Ready to fix errors!"**
4. **Paste your first error**
5. **Follow Copilot's fix instructions**
6. **Repeat for each error**

---

## YOU'VE GOT THIS!

Every error has a fix. This agent will help you fix them all. 🚀

**Start with:** Copy the ERROR FIXING MASTER PROMPT and paste into Copilot!
