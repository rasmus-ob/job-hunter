import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { JobsPage } from "./pages/JobsPage";
import "./styles.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <JobsPage />
  </StrictMode>,
);
