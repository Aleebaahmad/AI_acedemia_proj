# AcademiaIQ Visual Changelog

## 2026-12-10

### Custom Delete Confirmation
- Replaced all native browser `window.confirm()` calls on project, paper, and report deletion pages.
- Added a reusable accessible confirmation modal with warning icon, item name, impact description, backdrop, focus, Escape handling, and loading state.
- Added delete-specific copy for project-linked reports and paper/report records.
- The modal stays open while deletion is processing and closes only after API success.
- Added success and error notifications that dismiss from the interface.

### Authentication and Session GUI
- Preserved the AcademiaIQ dark academic interface while keeping password visibility controls.
- Added forgot-password and password-recovery UI states.
- Added a dedicated session-expired modal that redirects to sign-in.
- Added logout confirmation and disabled/loading button states.
- Protected routes retain their loading state instead of exposing protected content without authentication.

### Browser Verification
- Login page rendered successfully at `127.0.0.1:5173/login`.
- Registration completed and redirected to `/dashboard`.
- Dashboard rendered empty-state metrics and Supabase configuration warning.
- A disposable project was created through the browser.
- The custom delete modal rendered at desktop viewport with the project title and linked-data explanation.
- Escape closed the modal without deletion.
- Confirming delete removed the project and displayed a success notification.

### Visual Scope
- Reused existing Tailwind/Slate and blue/rose status palette.
- Modal layout adapts to mobile and desktop widths.
- Native dialog styling is no longer used for destructive actions.
