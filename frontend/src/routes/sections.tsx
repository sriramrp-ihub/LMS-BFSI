import type { RouteObject } from 'react-router';

import { lazy, Suspense } from 'react';
import { Navigate, Outlet } from 'react-router-dom';
import { varAlpha } from 'minimal-shared/utils';

import Box from '@mui/material/Box';
import LinearProgress, { linearProgressClasses } from '@mui/material/LinearProgress';

import { AuthLayout } from 'src/layouts/auth';
import { DashboardLayout } from 'src/layouts/dashboard';
import { ProtectedRoute } from 'src/auth/ProtectedRoute';
import { PublicRoute } from 'src/auth/PublicRoute';
import { RoleHomeRedirect, RoleRoute } from 'src/auth/RoleRoute';

// ----------------------------------------------------------------------

export const DashboardPage = lazy(() => import('src/pages/dashboard'));
export const BlogPage = lazy(() => import('src/pages/blog'));
export const UserPage = lazy(() => import('src/pages/user'));
export const SignInPage = lazy(() => import('src/pages/sign-in'));
export const SignUpPage = lazy(() => import('src/pages/sign-up'));
export const VerifyEmailPendingPage = lazy(() => import('src/pages/verify-email-pending'));
export const ForgotPasswordPage = lazy(() => import('src/pages/forgot-password'));
export const ResetPasswordPage = lazy(() => import('src/pages/reset-password'));
export const PendingApprovalPage = lazy(() => import('src/pages/pending-approval'));
export const AccountSuspendedPage = lazy(() => import('src/pages/account-suspended'));
export const UnauthorizedPage = lazy(() => import('src/pages/unauthorized'));
export const ProductsPage = lazy(() => import('src/pages/products'));
export const Page404 = lazy(() => import('src/pages/page-not-found'));

const renderFallback = () => (
  <Box
    sx={{
      display: 'flex',
      flex: '1 1 auto',
      alignItems: 'center',
      justifyContent: 'center',
    }}
  >
    <LinearProgress
      sx={{
        width: 1,
        maxWidth: 320,
        bgcolor: (theme) => varAlpha(theme.vars.palette.text.primaryChannel, 0.16),
        [`& .${linearProgressClasses.bar}`]: { bgcolor: 'text.primary' },
      }}
    />
  </Box>
);

export const routesSection: RouteObject[] = [
  {
    element: <ProtectedRoute />,
    children: [
      {
        element: (
          <DashboardLayout>
            <Suspense fallback={renderFallback()}>
              <Outlet />
            </Suspense>
          </DashboardLayout>
        ),
        children: [
          { index: true, element: <RoleHomeRedirect /> },
          { path: 'user', element: <UserPage /> },
          { path: 'products', element: <ProductsPage /> },
          { path: 'blog', element: <BlogPage /> },
        ],
      },
      {
        path: 'learner',
        element: <RoleRoute allowedRoles={['LEARNER']} />,
        children: [
          {
            element: (
              <DashboardLayout>
                <Suspense fallback={renderFallback()}>
                  <Outlet />
                </Suspense>
              </DashboardLayout>
            ),
            children: [{ index: true, element: <DashboardPage /> }],
          },
        ],
      },
      {
        path: 'instructor',
        element: <RoleRoute allowedRoles={['INSTRUCTOR']} />,
        children: [
          {
            element: (
              <DashboardLayout>
                <Suspense fallback={renderFallback()}>
                  <Outlet />
                </Suspense>
              </DashboardLayout>
            ),
            children: [{ index: true, element: <DashboardPage /> }],
          },
        ],
      },
      {
        path: 'admin',
        element: <RoleRoute allowedRoles={['ADMIN']} />,
        children: [
          {
            element: (
              <DashboardLayout>
                <Suspense fallback={renderFallback()}>
                  <Outlet />
                </Suspense>
              </DashboardLayout>
            ),
            children: [{ index: true, element: <DashboardPage /> }],
          },
        ],
      },
    ],
  },
  {
    element: <PublicRoute />,
    children: [
      {
        path: 'sign-in',
        element: (
          <AuthLayout>
            <SignInPage />
          </AuthLayout>
        ),
      },
      {
        path: 'sign-up',
        element: (
          <AuthLayout>
            <SignUpPage />
          </AuthLayout>
        ),
      },
      {
        path: 'verify-email-pending',
        element: (
          <AuthLayout>
            <VerifyEmailPendingPage />
          </AuthLayout>
        ),
      },
      {
        path: 'forgot-password',
        element: (
          <AuthLayout>
            <ForgotPasswordPage />
          </AuthLayout>
        ),
      },
      {
        path: 'reset-password',
        element: (
          <AuthLayout>
            <ResetPasswordPage />
          </AuthLayout>
        ),
      },
      {
        path: 'pending-approval',
        element: (
          <AuthLayout>
            <PendingApprovalPage />
          </AuthLayout>
        ),
      },
      {
        path: 'account-suspended',
        element: (
          <AuthLayout>
            <AccountSuspendedPage />
          </AuthLayout>
        ),
      },
    ],
  },
  {
    path: 'unauthorized',
    element: (
      <AuthLayout>
        <UnauthorizedPage />
      </AuthLayout>
    ),
  },
  {
    path: '404',
    element: <Page404 />,
  },
  { path: '*', element: <Page404 /> },
];
