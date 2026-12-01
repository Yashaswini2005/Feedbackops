# FeedbackOps: everyday user guide

## Choose your account

Open http://127.0.0.1:8501/ and select **Customer** or **Support staff** before signing in.
The page explains what that workspace does and changes the sign-in heading.
Use your existing email and password. If you choose the wrong account type, the
app tells you which option to select. Choosing an option does not change your
account permissions.

New customers can select **Create account**. Staff accounts are created by the
administrator using `scripts.create_support`; they cannot be registered publicly.

## Customer: get help with an order

1. From Home, choose **Send a complaint**. Enter the order reference and describe
   what happened. Follow the form hints, submit once and wait for the receipt.
2. Open **My Tickets** to see your complaints. Readable column names and order
   references help you identify the right complaint. Use **Clear search and filters**
   if a search hides your records.
3. Select a receipt from the list, or open **Track Complaint**, choose one of your
   complaints and press **Open selected complaint**. You can still enter a ticket
   number manually. Only your own complaints are available.
4. Read the status explanation, next step and support updates. Send requested
   details when support asks for them.
5. After resolution, confirm whether the issue is solved and leave feedback.
   Saved feedback is displayed so you know it was received. Reopening starts a
   new resolution cycle, which can receive its own feedback later.

## Support staff: handle a complaint

1. Use the dashboard shortcuts to review complaints, check service health or
   open the MLOps Control Center.
2. In Ticket Management, search or filter the queue. Clear the filters if a
   complaint is hidden. Choose a complaint using its order, customer and status.
3. Read the complaint and history, check its category and start investigating.
4. Record the checks you actually performed. Write a reply or review an AI draft
   before publishing it. Save the relevant changes using the button in that section.
5. Resolve the complaint after recording the outcome. Read the customer's reply
   or feedback and continue investigating when an issue is reopened.

Use the sidebar to change pages or sign out. The signed-in role and current
workspace are shown in the interface. Help explains common tasks and account setup.

## Run an existing installation

In VS Code, open the FeedbackOps folder and run in its PowerShell terminal:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Refresh the browser after updating the app. If imported Python modules still show
an older interface, stop the server with Ctrl+C and run the command again.
