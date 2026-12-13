import * as React from 'react'
import { Link, type LinkProps } from 'react-router-dom'
import { buttonClassName, cn, type ButtonSize, type ButtonVariant } from '@/utils/cn'

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant
  size?: ButtonSize
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = 'primary', size = 'md', type = 'button', ...props }, ref) => {
    return (
      <button
        ref={ref}
        type={type}
        className={buttonClassName(variant, size, className)}
        {...props}
      />
    )
  },
)
Button.displayName = 'Button'

interface LinkButtonProps extends LinkProps {
  variant?: ButtonVariant
  size?: ButtonSize
}

export function LinkButton({
  className,
  variant = 'primary',
  size = 'md',
  ...props
}: LinkButtonProps) {
  return <Link className={buttonClassName(variant, size, className)} {...props} />
}

export function Badge({
  children,
  tone = 'neutral',
  className,
}: {
  children: React.ReactNode
  tone?: 'neutral' | 'accent' | 'cyan' | 'success' | 'warning'
  className?: string
}) {
  const tones = {
    neutral: 'bg-[var(--lv-surface-muted)] text-[var(--lv-ink-muted)] border-[var(--lv-border)]',
    accent: 'bg-[var(--lv-accent-soft)] text-[var(--lv-accent)] border-transparent',
    cyan: 'bg-cyan-500/10 text-[var(--lv-cyan)] border-cyan-500/20',
    success: 'bg-emerald-500/10 text-[var(--lv-success)] border-emerald-500/20',
    warning: 'bg-amber-500/10 text-[var(--lv-warning)] border-amber-500/20',
  }
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium border',
        tones[tone],
        className,
      )}
    >
      {children}
    </span>
  )
}

export function Input({
  className,
  ...props
}: React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn(
        'w-full h-10 px-3.5 rounded-xl text-sm bg-[var(--lv-surface)] text-[var(--lv-ink)] border border-[var(--lv-border-strong)] placeholder:text-[var(--lv-ink-subtle)] focus:outline-none focus:border-[var(--lv-accent)] transition-colors',
        className,
      )}
      {...props}
    />
  )
}

export function Textarea({
  className,
  ...props
}: React.TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <textarea
      className={cn(
        'w-full p-3.5 rounded-xl text-sm bg-[var(--lv-surface)] text-[var(--lv-ink)] border border-[var(--lv-border-strong)] placeholder:text-[var(--lv-ink-subtle)] focus:outline-none focus:border-[var(--lv-accent)] transition-colors resize-y',
        className,
      )}
      {...props}
    />
  )
}

export function Surface({
  children,
  className,
  muted = false,
}: {
  children: React.ReactNode
  className?: string
  muted?: boolean
}) {
  return (
    <div
      className={cn(
        'rounded-2xl transition-colors',
        muted ? 'lv-surface-muted' : 'lv-surface',
        className,
      )}
    >
      {children}
    </div>
  )
}
