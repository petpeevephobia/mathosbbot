# MathOS Bot - Smart Image Grading Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    USER STARTS PROCESS                         │
└─────────────────────┬───────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                    /practice COMMAND                           │
│  • Generate worksheet with 15 solutions                       │
│  • Create Google Doc with questions and solutions             │
│  • Store worksheet content globally                           │
└─────────────────────┬───────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                    USER COMPLETES WORKSHEET                    │
│  • Works on problems 1-15 on paper                            │
│  • Takes photos of their work                                 │
└─────────────────────┬───────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                    USER SENDS FIRST IMAGE                      │
│  • Bot downloads and processes image                           │
│  • Extracts OCR text                                           │
│  • Analyzes solution coverage                                  │
└─────────────────────┬───────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                    SMART ANALYSIS                              │
│                                                                 │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │  100% COVERAGE  │  │  80%+ COVERAGE  │  │  <80% COVERAGE  │ │
│  │                 │  │                 │  │                 │ │
│  │ Found all 15    │  │ Found 12/15     │  │ Found 8/15      │ │
│  │ solutions       │  │ solutions       │  │ solutions       │ │
│  │                 │  │                 │  │                 │ │
│  │ ┌─────────────┐ │  │ ┌─────────────┐ │  │ ┌─────────────┐ │ │
│  │ │ PROCESS     │ │  │ │ PROCESS     │ │  │ │ COLLECTION  │ │ │
│  │ │ IMMEDIATELY │ │  │ │ WITH HIGH   │ │  │ │ MODE        │ │ │
│  │ │             │ │  │ │ CONFIDENCE  │ │  │ │             │ │ │
│  │ └─────────────┘ │  │ └─────────────┘ │  │ └─────────────┘ │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────┬───────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                    COLLECTION MODE                             │
│                                                                 │
│  User sends Image 1 (Solutions 1-10)                           │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ Bot: "Found 10/15 solutions (66.7% complete)"          │   │
│  │ Bot: "Missing: [11, 12, 13, 14, 15]"                   │   │
│  │ Bot: "Send more images to complete the worksheet!"     │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  User sends Image 2 (Solutions 11-13)                         │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ Bot: "Found 13/15 solutions (86.7% complete)"          │   │
│  │ Bot: "Missing: [14, 15]"                               │   │
│  │ Bot: "Almost complete! Send one more image."            │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  User sends Image 3 (Solutions 14-15)                         │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ Bot: "All solutions found! Processing complete."       │   │
│  │ Bot: "🔄 Processing now..."                             │   │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────┬───────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                    PROCESSING PHASE                             │
│                                                                 │
│  1. Combine OCR text from all images                           │
│  2. Extract student answers (1-15)                            │
│  3. Parse worksheet questions and solutions                   │
│  4. Send to AI for grading                                    │
│  5. Format and send results                                    │
│  6. Clear collection data                                      │
└─────────────────────┬───────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                    GRADING RESULTS                              │
│                                                                 │
│  📊 GRADING RESULTS                                            │
│                                                                 │
│  ✅ Question 1: C - Correct answer                             │
│  ✅ Question 2: C - Correct answer                             │
│  ⚠️ Question 3: P - Partially correct, minor error           │
│  ❌ Question 4: I - Incorrect approach                         │
│  ...                                                           │
│                                                                 │
│  ────────────────────────────────────────────────────────────  │
│  Total Score: 13.5/15                                          │
│  Percentage: 90.0%                                             │
│  Letter Grade: A                                               │
│                                                                 │
│  🎉 Excellent work! You've mastered this material!             │
└─────────────────────────────────────────────────────────────────┘
```

## 🔄 Alternative Flows

### **Timeout Flow:**
```
User waits 5 minutes without sending images
└── Bot: "❌ Image collection session has expired. Please start over."
```

### **Maximum Images Flow:**
```
User sends 10th image
└── Bot: "📊 Maximum of 10 images reached. Processing what we have."
```

### **Manual Processing Flow:**
```
User: /process
└── Bot: "🔄 Processing now..." (processes all collected images)
```

### **Error Recovery Flows:**
```
OCR Failure:
└── Bot: "❌ I couldn't read any text from your image. Please try again."

No Numbered Answers:
└── Bot: "❌ I couldn't find any numbered answers. Please number your answers."

No Worksheet:
└── Bot: "❌ No worksheet found. Please generate a practice session first."
```

## 🎯 Key Decision Points

### **First Image Analysis:**
- **Complete (100%)** → Process immediately
- **High Coverage (80%+)** → Process with confidence
- **Low Coverage (<80%)** → Start collection mode

### **Collection Mode Decisions:**
- **All solutions found** → Stop collecting, process
- **High coverage + few missing** → Continue collecting
- **Low coverage + many missing** → Stop collecting, process
- **Max images reached** → Stop collecting, process
- **Session timeout** → Stop collecting, process

### **Processing Triggers:**
- **Immediate**: All solutions found in first image
- **Auto**: After 10 seconds of inactivity
- **Manual**: User sends `/process` command
- **Forced**: Maximum images reached or session timeout
