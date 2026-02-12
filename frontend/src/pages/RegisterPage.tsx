import { useEffect } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useAppDispatch, useAppSelector } from '@/store/hooks'
import { register as registerThunk, clearError } from '@/store/slices/authSlice'
import { Button, Input, Select, Card, Alert } from '@/components/common'

// Zod validation schema
const registerSchema = z.object({
  email: z.string().email('Invalid email address'),
  password: z.string().min(6, 'Password must be at least 6 characters'),
  confirmPassword: z.string(),
  name: z.string().min(1, 'Name is required'),
  role: z.enum(['employee', 'hr_admin']).default('employee'),
  department: z.string().optional(),
}).refine((data) => data.password === data.confirmPassword, {
  message: "Passwords don't match",
  path: ["confirmPassword"],
})

type RegisterFormData = z.infer<typeof registerSchema>

const RegisterPage = () => {
  const navigate = useNavigate()
  const dispatch = useAppDispatch()
  const { loading, error, isAuthenticated } = useAppSelector((state) => state.auth)

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterFormData>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      role: 'employee',
    },
  })

  // Redirect if already authenticated
  useEffect(() => {
    if (isAuthenticated) {
      navigate('/')
    }
  }, [isAuthenticated, navigate])

  const onSubmit = async (data: RegisterFormData) => {
    dispatch(clearError())
    const result = await dispatch(registerThunk({
      email: data.email,
      password: data.password,
      name: data.name,
      role: data.role,
      department: data.department,
    }))
    
    if (registerThunk.fulfilled.match(result)) {
      navigate('/dashboard')
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-background py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-md w-full space-y-8">
        {/* Header */}
        <div className="text-center">
          <div className="flex justify-center mb-4">
            <video 
              src="/aastu-logo.mp4" 
              autoPlay 
              loop 
              muted 
              playsInline
              className="w-16 h-16 rounded-lg object-cover"
            />
          </div>
          <h2 className="text-2xl font-bold text-textPrimary mb-2">
            Create your account
          </h2>
          <p className="text-sm text-textSecondary">
            Join AASTU Fitness and start your wellness journey today.
          </p>
        </div>

        <Card className="border-2 border-border">
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
            {error && (
              <Alert variant="error" onClose={() => dispatch(clearError())}>
                {error}
              </Alert>
            )}

            <Input
              label="Full Name"
              type="text"
              placeholder="John Doe"
              {...register('name')}
              error={errors.name?.message}
              required
            />

            <Input
              label="Email address"
              type="email"
              placeholder="you@example.com"
              {...register('email')}
              error={errors.email?.message}
              required
              autoComplete="email"
            />

            <Input
              label="Password"
              type="password"
              placeholder="At least 6 characters"
              {...register('password')}
              error={errors.password?.message}
              required
              autoComplete="new-password"
            />

            <Input
              label="Confirm Password"
              type="password"
              placeholder="Confirm your password"
              {...register('confirmPassword')}
              error={errors.confirmPassword?.message}
              required
              autoComplete="new-password"
            />

            <Select
              label="Role"
              {...register('role')}
              error={errors.role?.message}
              options={[
                { value: 'employee', label: 'Employee' },
                { value: 'hr_admin', label: 'HR Admin' },
              ]}
              helperText="Select your role in the organization"
            />

            <Input
              label="Department (Optional)"
              type="text"
              placeholder="Engineering, Sales, etc."
              {...register('department')}
              error={errors.department?.message}
            />

            <Button
              type="submit"
              variant="primary"
              size="lg"
              fullWidth
              isLoading={loading}
              disabled={loading}
            >
              {loading ? 'Creating account...' : 'Create Account'}
            </Button>
          </form>
        </Card>

        <div className="text-center">
          <p className="text-textSecondary text-sm">
            Already have an account?{' '}
            <Link to="/login" className="font-semibold text-primary hover:text-primary-dark">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  )
}

export default RegisterPage
