"use client";

import { VIBE_LIST } from "@/data/vibes";
import { useTheme } from "@/context/ThemeContext";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { Modal } from "@/components/ui/Modal";
import { ProgressRing } from "@/components/ui/ProgressRing";
import { Stepper } from "@/components/ui/Stepper";
import { useState } from "react";

export default function DesignPage() {
  const { setVibe } = useTheme();
  const [modalOpen, setModalOpen] = useState(false);

  return (
    <div className="mx-auto w-full max-w-7xl px-5 py-16 sm:px-8">
      <header className="mb-12 border-b border-[var(--hairline)] pb-8">
        <p className="mb-3 text-xs font-semibold uppercase tracking-[0.08em] text-muted">
          Internal system
        </p>
        <h1 className="font-display text-[var(--type-display)] leading-[1.05]">
          Design system
        </h1>
      </header>

      <section className="mb-14">
        <h2 className="mb-5 text-[var(--type-section)] font-display">Vibes</h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {VIBE_LIST.map((vibe) => (
            <button
              key={vibe.id}
              type="button"
              data-vibe={vibe.id}
              onClick={() => setVibe(vibe.id)}
              className="rounded-[var(--radius-lg)] border border-[var(--hairline)] bg-[var(--surface)] p-4 text-left shadow-[var(--shadow-sm)] transition-transform hover:-translate-y-1"
            >
              <div className="mb-8 flex gap-1.5">
                <span className="h-7 flex-1 rounded-full bg-[var(--primary)]" />
                <span className="h-7 flex-1 rounded-full bg-[var(--secondary)]" />
                <span className="h-7 flex-1 rounded-full bg-[var(--accent)]" />
              </div>
              <p className="font-display text-lg text-[var(--ink)]">{vibe.name}</p>
              <p className="mt-1 text-sm text-[var(--muted)]">{vibe.tagline}</p>
            </button>
          ))}
        </div>
      </section>

      <section className="grid gap-8 lg:grid-cols-2">
        <Card>
          <h2 className="mb-5 text-2xl font-display">Actions and states</h2>
          <div className="flex flex-wrap gap-3">
            <Button>Primary action</Button>
            <Button variant="secondary">Secondary</Button>
            <Button variant="outline">Outline</Button>
            <Button variant="ghost">Ghost</Button>
            <Button variant="danger">Danger</Button>
            <Button disabled>Disabled</Button>
          </div>
        </Card>

        <Card>
          <h2 className="mb-5 text-2xl font-display">Badges and input</h2>
          <div className="mb-5 flex flex-wrap gap-2">
            <Badge>In stock</Badge>
            <Badge variant="accent">New drop</Badge>
            <Badge variant="warning">Low stock</Badge>
          </div>
          <label className="grid gap-2 text-sm">
            Email address
            <Input placeholder="you@example.com" type="email" />
          </label>
        </Card>

        <Card>
          <h2 className="mb-5 text-2xl font-display">Progress</h2>
          <div className="grid gap-6 sm:grid-cols-[1fr_auto] sm:items-center">
            <Stepper
              steps={[
                { id: "space", label: "Space" },
                { id: "budget", label: "Budget" },
                { id: "vibe", label: "Vibe" },
                { id: "items", label: "Items" },
                { id: "review", label: "Review" },
              ]}
              currentStepIndex={2}
            />
            <ProgressRing value={72} size={72} label="Vibe score" />
          </div>
        </Card>

        <Card>
          <h2 className="mb-5 text-2xl font-display">Dialog</h2>
          <Button variant="secondary" onClick={() => setModalOpen(true)}>
            Open modal
          </Button>
          <Modal
            isOpen={modalOpen}
            onClose={() => setModalOpen(false)}
            title="Quiet confirmation"
            description="A focused overlay for a clear decision."
          >
            <div className="flex justify-end gap-3">
              <Button variant="ghost" onClick={() => setModalOpen(false)}>Cancel</Button>
              <Button onClick={() => setModalOpen(false)}>Confirm</Button>
            </div>
          </Modal>
        </Card>
      </section>
    </div>
  );
}
