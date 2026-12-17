# AttendAI

AttendAI is a Django-based prototype for reviewing attendance from recorded video. It was developed as an internship project to explore computer vision, background processing and human-reviewed attendance workflows.

The application accepts MP4 recordings, samples video frames, generates face-detection evidence and provides a staff workspace for reviewing suggestions. Attendance is recorded only after an authorized reviewer confirms a suggestion. Demo records are kept separate from real attendance.

## Features

- Staff authentication and permission-based access.
- Employee directory and reference-photo management.
- MP4 upload, recording queue and processing status.
- Face detection using OpenCV and YuNet.
- Evidence review, manual employee assignment, confirmation and rejection.
- Date-based attendance reports and CSV export.
- Responsive dashboard with attendance trends and periodic status updates.
- Login rate limiting, upload validation and authorization tests.
- Local scripts for detection benchmarking and evaluation.

## Workflow

```mermaid
flowchart LR
    A[Staff uploads MP4] --> B[Recording queue]
    B --> C[Background worker]
    C --> D[OpenCV frame extraction]
    D --> E[YuNet face detection]
    E --> F[Evidence and suggestions]
    F --> G{Staff review}
    G -->|Confirm| H[Attendance record]
    G -->|Reject| I[Rejected suggestion]
    H --> J[Reports and CSV]
```

Real recordings use manual identity assignment. An opt-in local volunteer demo can produce SFace suggestions against consenting enrolled volunteers, never official attendance. Uncertain matches remain review-only. The proposed matching configuration has not been calibrated on volunteer recordings. A detection count is not a count of unique employees.

## Technology

| Component | Technology |
| --- | --- |
| Language | Python 3.12 |
| Web application | Django, HTML, CSS, JavaScript |
| Video processing | OpenCV, NumPy |
| Face detection | YuNet (ONNX) |
| Opt-in volunteer demo | SFace (ONNX), cosine similarity |
| Image validation | Pillow |
| Development database | SQLite |
| Authentication | Django Authentication, Django Axes |
| Testing | Django TestCase |
| Version control | Git |

## Local setup

With Python 3.12 installed, clone the repository and open its root directory (the directory containing `manage.py`).

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py setup_roles
python manage.py createsuperuser
```

The virtual environment activation command above is for macOS/Linux. On Windows, use `.venv\Scripts\activate` in Command Prompt.

### Model weights and test inputs

Place the YuNet ONNX weights expected by the processing scripts in `model_weights/`. The upstream [OpenCV Zoo face detector](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) documents the model and its licensing. Use the filename configured in the local processing pipeline.

Model binaries, personal photographs, CCTV footage and generated evidence are intentionally excluded from the repository. Use authorized or synthetic test material only. Additional model files, if required by experimental scripts, must be obtained from their respective sources under their applicable licenses.

### Start the application

In the first terminal:

```bash
python manage.py runserver
```

In a second terminal, activate the same environment and start the worker:

```bash
source .venv/bin/activate
python manage.py worker
```

Open http://127.0.0.1:8000/ and sign in using the local staff account.

The Django development server is for local development only. The production settings module is a starting point for hardening, not a complete deployment configuration.

## Application routes

| Route | Purpose |
| --- | --- |
| `/` | Dashboard entry point |
| `/attendance/employees/` | Employee management |
| `/attendance/recordings/` | Recording management |
| `/attendance/recordings/upload/` | Upload video |
| `/attendance/review/` | Review detection evidence |
| `/attendance/report/` | Attendance reporting |
| `/admin/` | Django administration |

## Testing and evaluation

```bash
python manage.py check
python manage.py test attendance
python manage.py makemigrations --check --dry-run
python -m pip check
```

The detection benchmarking script compares frame-sampling rates and records runtime, inference latency and detection counts. The evaluation script exports sample frames for manual annotation and calculates precision, recall and F1 from the annotations. These metrics describe face detection, not identity recognition accuracy. Results depend on footage quality and hardware; no unverified benchmark numbers are claimed here.

## Security and limitations

- Staff permissions restrict access to application operations; login rate limiting provides baseline protection against repeated failures.
- Private media and local databases must not be published. Upload validation is an initial screening measure, not a guarantee that a file is safe.
- Demo suggestions are not official attendance. Real attendance decisions require authorized human review and appropriate privacy controls.
- The application is a local prototype, not a certified security or production-ready system. Broader access-control testing, operational monitoring, retention policies, deployment hardening and authenticated load testing remain important before real use.
- SQLite and the local processing worker are suitable for development. PostgreSQL, a robust job queue and a production application server are possible next steps.

## Development roadmap

The work was organized around an original 30-day internship roadmap, summarized here by milestone rather than as a record of actual completion dates.

| Planned window | Milestone |
| --- | --- |
| Days 1–5 | Python environment, Git, video ingestion and frame extraction |
| Days 6–10 | Face detection pipeline and evidence generation |
| Days 11–15 | Processing experiments and attendance suggestion workflow |
| Days 16–20 | Django models, staff administration, uploads and background processing |
| Days 21–24 | Verification workflow, reporting and CSV exports |
| Days 25–30 | Unified frontend, dashboard analytics and integration testing |

Follow-up work extends the prototype with security configuration, login rate limiting, role-based permissions, validation, request logging, database optimization and benchmarking. These improvements are tracked separately from the original roadmap.

## Development notes

This is an AI-assisted internship project. Local setup, integration, debugging and testing were carried out as part of the development work. The repository is intended to document the implementation and its limitations, not to claim an independent production-ready biometric system.

## Optional consenting-volunteer recognition demo

This mode is separate from synthetic demo mode and detection-only real recordings. It is restricted to an authorized local volunteer evaluation; do not enable it for ordinary workplace CCTV. Use documented consent for everyone recorded, including unenrolled volunteers used to test Unknown outcomes. Only the demonstration attendance table is written.

1. Set the `volunteer_opt_in` checkbox for two to five consenting volunteers in the employee form.
2. Add two or three authorized, distinct, clear reference photographs per opted-in volunteer using their **Reference photo** action. Exactly one face must be detected in each reference; the worker rejects an invalid enrollment.
3. Obtain the YuNet detector (`face_detection_yunet_2023mar.onnx`) and SFace recognizer (`face_recognition_sface_2021dec.onnx`) from the [OpenCV face detection and recognition tutorial](https://docs.opencv.org/4.x/d0/dd4/tutorial_dnn_face.html), subject to their model licenses. Put them in `model_weights/`; they are not included in the repository.
4. Upload a separate consenting-volunteer MP4 no longer than two minutes with both **Demo mode** and **Volunteer matching** selected. Queue it and run the standard worker.
5. Inspect known/Unknown suggestions, cosine scores and crops. Confirm only correct proposals; Unknown/withdrawn consent permits rejection only. Filter reports to Demo. Real-mode exports are unchanged.

Reference embeddings are computed in process memory for each job; no embedding database is created. The starting cosine threshold is 0.50 and the minimum margin over the next identity is 0.08; these are unvalidated test settings rather than calibrated accuracy guarantees. The threshold settings can be overridden locally using Django settings `VOLUNTEER_MATCH_THRESHOLD` and `VOLUNTEER_MATCH_MARGIN`. The application still requires an independent human review. Do not use demo matches for employment, pay or other official decisions.

Revoke consent by unchecking the volunteer option, and remove reference images and demo artifacts under your approved retention process. The application does not implement automated physical file deletion or complete consent management.

### Local signing key

The local Django signing key is generated at process startup if `DJANGO_SECRET_KEY` is not set; existing sessions may expire after a restart. Set a private environment value for stable local sessions. Production settings require an environment-provided secret. Never publish a real signing key.
