import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import CalendarSyncView from "./views/CalendarSyncView";
import ProtectedRoute from "./components/ProtectedRoute";
import LoginView from "./views/LoginView";
import RegisterView from "./views/RegisterView";
import DashboardView from "./views/DashboardView";
import PrereqVerifyView from "./views/PrereqVerifyView";
import TutorProfileView from "./views/TutorProfileView";
import TutorMatchView from "./views/TutorMatchView";
import TutorSlotsView from "./views/TutorSlotsView";
import BookSessionView from "./views/BookSessionView";
import PaymentsView from "./views/PaymentsView";
import TutorEarningsView from "./views/TutorEarningsView";
import TutorReviewsView from "./views/TutorReviewsView";
import IssueReportView from "./views/IssueReportView";
import DisputeArbitrationView from "./views/DisputeArbitrationView";
import WaitlistQueueView from "./views/WaitlistQueueView";
import TutorBadgeView from "./views/TutorBadgeView";
import AdminAnalyticsView from "./views/AdminAnalyticsView";
import MaterialHubView from "./views/MaterialHubView";
import ExamRoadmapView from "./views/ExamRoadmapView";
import SentimentDashboardView from "./views/SentimentDashboardView";
import CampusMapView from "./views/CampusMapView";
import LiveChatView from "./views/LiveChatView";
import OCRVerificationView from "./views/OCRVerificationView";
import AlertsView from "./views/AlertsView";
import QRCheckInView from "./views/QRCheckInView";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginView />} />
          <Route path="/register" element={<RegisterView />} />
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute>
                <DashboardView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/issues"
            element={
              <ProtectedRoute>
                <IssueReportView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/disputes"
            element={
              <ProtectedRoute>
                <DisputeArbitrationView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/waitlist"
            element={
              <ProtectedRoute>
                <WaitlistQueueView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/verify"
            element={
              <ProtectedRoute>
                <PrereqVerifyView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/profile"
            element={
              <ProtectedRoute>
                <TutorProfileView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/find-tutor"
            element={
              <ProtectedRoute>
                <TutorMatchView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/my-slots"
            element={
              <ProtectedRoute>
                <TutorSlotsView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/sessions"
            element={
              <ProtectedRoute>
                <BookSessionView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/payments"
            element={
              <ProtectedRoute>
                <PaymentsView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/earnings"
            element={
              <ProtectedRoute>
                <TutorEarningsView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/tutors/:tutorId/reviews"
            element={
              <ProtectedRoute>
                <TutorReviewsView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/calendar"
            element={
              <ProtectedRoute>
                <CalendarSyncView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/badges"
            element={
              <ProtectedRoute>
                <TutorBadgeView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/analytics"
            element={
              <ProtectedRoute>
                <AdminAnalyticsView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/materials"
            element={
              <ProtectedRoute>
                <MaterialHubView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/roadmaps"
            element={
              <ProtectedRoute>
                <ExamRoadmapView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/sentiments"
            element={
              <ProtectedRoute>
                <SentimentDashboardView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/campus-map"
            element={
              <ProtectedRoute>
                <CampusMapView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/chat"
            element={
              <ProtectedRoute>
                <LiveChatView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/ocr"
            element={
              <ProtectedRoute>
                <OCRVerificationView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/alerts"
            element={
              <ProtectedRoute>
                <AlertsView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/attendance"
            element={
              <ProtectedRoute>
                <QRCheckInView />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}