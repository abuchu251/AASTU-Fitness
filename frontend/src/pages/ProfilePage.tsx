import { useState, useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useAppSelector, useAppDispatch } from '@/store/hooks'
import { Button, Input, Card, Alert } from '@/components/common'
import { authApi } from '@/services/api'
import { setUser } from '@/store/slices/authSlice'

const profileSchema = z.object({
  name: z.string().min(1, 'Name is required'),
  email: z.string().email('Invalid email address'),
  department: z.string().optional(),
})

type ProfileFormData = z.infer<typeof profileSchema>

const ProfilePage = () => {
  const dispatch = useAppDispatch()
  const { user } = useAppSelector((state) => state.auth)
  const [loading, setLoading] = useState(false)
  const [success, setSuccess] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isDirty },
  } = useForm<ProfileFormData>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      name: user?.name || '',
      email: user?.email || '',
      department: user?.department || '',
    },
  })

  useEffect(() => {
    if (user) {
      reset({
        name: user.name || '',
        email: user.email || '',
        department: user.department || '',
      })
    }
  }, [user, reset])

  const onSubmit = async (data: ProfileFormData) => {
    setLoading(true)
    setError(null)
    setSuccess(false)

    try {
      const token = localStorage.getItem('auth_token')
      if (!token || !user?.user_id) {
        throw new Error('Not authenticated')
      }

      const updatedUser = await authApi.updateProfile(token, {
        name: data.name,
        department: data.department,
      })

      dispatch(setUser(updatedUser))
      setSuccess(true)
      setTimeout(() => setSuccess(false), 3000)
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Failed to update profile')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-secondary rounded-lg p-6 text-white relative overflow-hidden">
        <div className="relative z-10">
          <h1 className="text-2xl font-bold mb-1">Profile Settings</h1>
          <p className="text-sm text-textSecondary">Manage your account information</p>
        </div>
        <div className="absolute bottom-0 left-0 right-0 h-1 bg-primary"></div>
      </div>

      <div className="max-w-2xl">
        <Card className="p-6">
          {/* Profile Avatar */}
          <div className="flex items-center space-x-4 mb-6 pb-6 border-b border-border">
            <div className="w-16 h-16 bg-primary rounded-full flex items-center justify-center">
              <span className="text-secondary font-bold text-2xl">
                {user?.name?.charAt(0).toUpperCase() || user?.email?.charAt(0).toUpperCase() || 'U'}
              </span>
            </div>
            <div>
              <h2 className="text-lg font-semibold text-textPrimary">{user?.name || 'User'}</h2>
              <p className="text-sm text-textSecondary capitalize">{user?.role?.replace('_', ' ')}</p>
            </div>
          </div>

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
            {error && (
              <Alert variant="error" onClose={() => setError(null)}>
                {error}
              </Alert>
            )}

            {success && (
              <Alert variant="success">
                Profile updated successfully!
              </Alert>
            )}

            <Input
              label="Full Name"
              type="text"
              placeholder="Your name"
              {...register('name')}
              error={errors.name?.message}
              required
            />

            <Input
              label="Email Address"
              type="email"
              placeholder="you@example.com"
              {...register('email')}
              error={errors.email?.message}
              disabled
              helperText="Email cannot be changed"
            />

            <Input
              label="Department"
              type="text"
              placeholder="Engineering, Sales, etc."
              {...register('department')}
              error={errors.department?.message}
            />

            <div className="pt-4">
              <Button
                type="submit"
                variant="primary"
                isLoading={loading}
                disabled={loading || !isDirty}
              >
                {loading ? 'Saving...' : 'Save Changes'}
              </Button>
            </div>
          </form>
        </Card>

        {/* Account Info */}
        <Card className="p-6 mt-6">
          <h3 className="text-lg font-semibold text-textPrimary mb-4">Account Information</h3>
          <div className="space-y-3 text-sm">
            <div className="flex justify-between">
              <span className="text-textSecondary">User ID</span>
              <span className="text-textPrimary font-mono text-xs">{user?.user_id}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Role</span>
              <span className="text-textPrimary capitalize">{user?.role?.replace('_', ' ')}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Status</span>
              <span className={`font-medium ${user?.is_active ? 'text-green-500' : 'text-red-500'}`}>
                {user?.is_active ? 'Active' : 'Inactive'}
              </span>
            </div>
            {user?.created_at && (
              <div className="flex justify-between">
                <span className="text-textSecondary">Member Since</span>
                <span className="text-textPrimary">
                  {new Date(user.created_at).toLocaleDateString()}
                </span>
              </div>
            )}
          </div>
        </Card>
      </div>
    </div>
  )
}

export default ProfilePage






