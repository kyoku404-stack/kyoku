import React, { useEffect } from 'react';
import { RouterProvider } from 'react-router-dom';
import { router } from '@/routes';
import { useAuthStore } from '@/store/useAuthStore';
import { Providers } from './Providers';

export const App: React.FC = () => {
  const { isAuthenticated, setAuth } = useAuthStore();

  useEffect(() => {
    if (
      import.meta.env.MODE !== 'test' &&
      !isAuthenticated &&
      typeof window !== 'undefined' &&
      !sessionStorage.getItem('keep_demo_seeded')
    ) {
      sessionStorage.setItem('keep_demo_seeded', 'true');
      setAuth(
        {
          id: 'user-alex-rivera-01',
          organization_id: 'org-acme-enterprise-01',
          email: 'alex.rivera@acme-enterprise.com',
          full_name: 'Alex Rivera',
          role: 'OrgAdmin',
          is_active: true,
          created_at: new Date().toISOString(),
        },
        'mock_jwt_access_token_demo',
      );
    }
  }, [isAuthenticated, setAuth]);

  return (
    <Providers>
      <RouterProvider router={router} />
    </Providers>
  );
};

export default App;
