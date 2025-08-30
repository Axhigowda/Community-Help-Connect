# Community Help Connect


#### Description:

**Community Help Connect** is a web application built to make neighborly support easy, safe, and transparent. Anyone in a community can use it to post help requests—maybe you need someone to walk your dog, help with errands, or tutor your child—and find local volunteers ready to lend a hand. At the same time, volunteers can browse requests and sign up for activities that match their availability and interests. Using the app, every member of a community can connect, share skills, and create a positive local impact one small act at a time.

## What does this project do?

- **User Registration & Profiles:**
  Each person registers with a unique username and password, and adds a short bio and contact info for easy communication. Once logged in, they can update their profile at any time.

- **Help Requests:**
  Any authenticated user can post a help request describing their needs. Requests include a descriptive title and details about what tasks need doing. All requests show up on the homepage so volunteers can see what’s needed. Examples might be: “Need Help Walking My Dog” or “Looking for Math Tutor for Weekend”.

- **Volunteer Sign-Up:**
  Users browsing requests can click to volunteer for any posting. The system tracks who volunteers for each request and prevents users from volunteering more than once for the same post. Volunteers are listed by username on the request detail page so help seekers know who is supporting them.

- **Messaging:**
  Every user has access to direct messaging. Once a volunteer signs up, the help requester and volunteer can exchange private messages within the app, making it easy to coordinate timing, meeting spots, or share extra details safely.

- **Profile Pages:**
  Each user has a profile page listing their information, help history (requests posted), and volunteer record (tasks they've signed up to help with). Users can edit their own bios and contact information, and review their past community involvement.

- **Admin Controls:**
  Admin users have special dashboards where they can see all users, requests, and messages. They can delete content or users as needed to keep the app friendly, safe, and spam-free.

- **Responsive UI:**
  The entire user interface is built with Bootstrap, making it clear, modern, and fully functional on both desktop and mobile devices.

## Project Files

- **app.py:** Contains all application logic, routing, authentication, database actions, volunteer logic, messaging, and admin routines.
- **schema.sql:** Initialize all required SQLite tables: users, requests, volunteers, and messages.
- **templates/**: All the HTML (Jinja2) templates for every user interface page: homepage, registration, login, help requests, request details, profile pages, messaging center, and admin dashboards.
- **community_help.db:** Database file created automatically; stores all data persistently.

## How the Features Work

When a user registers, their information is stored securely and they’re taken to the homepage where they see all active help requests. From here, they can create their own request, or review the posts of others. For each request, a detailed page shows who created it, what is needed, and which users have volunteered.

Volunteer sign-ups are managed so each user can only volunteer once per request; this eliminates confusion and keeps everyone accountable. Messaging between volunteers and help seekers is routed through the application, supporting privacy and safety. Admins—whose accounts are flagged with `is_admin` in the database—see extra views that show statistics, and allow for direct management of any problematic content.

The project emphasizes clarity for users, safety for personal data, and ease of use for both volunteers and help seekers.

## Design Decisions

- **SQLite chosen for database:** Reliable for small communities and easy to deploy with Flask. No external configuration or credentials needed.
- **Password Security:** All passwords are hashed before storage using Werkzeug, preventing direct retrieval in any scenario.
- **Authentication and Authorization:** Registration is simple, without outside logins; all sensitive features check authentication and roles.
- **Profile and Messaging Simplicity:** Messaging is strictly one-to-one for safety and simplicity. Profile pages show personal history but not contact info by default to non-owners, keeping privacy in mind.
- **Bootstrap UI:** Used to quickly achieve a professional, clear, and robust interface with no extra design overhead.
- **Admin Controls:** Dashboard pages for data management, with clear delete buttons and statistics displays.
- **Volunteer Logic:** Ensures a user can't volunteer for the same request twice, and all volunteer activity is visible and accountable.
- **Scalability:** The app is structured so it can be expanded in the future—adding neighborhoods, advanced admin roles, group messaging, or more.

## How to Use, Test, and Expand

To experience the project fully:
- Register two or more accounts and fill out the profile info.
- Post several help requests with clear titles and details.
- Log in as a different user and volunteer for those requests.
- Message between users to coordinate—in real life, this might mean picking a meeting time or confirming a location.
- As an admin user, review the dashboards and delete test data as needed.

### Example Help Request:
> **Title:** Need Help Walking My Dog
> **Description:** Recovering from surgery, seeking someone to walk Bruno in the nearby park for 30 minutes, any evening this week. Leash and treats provided; flexible with timing.

By including meaningful help requests and real user data, you can quickly see the social impact this platform could achieve.
