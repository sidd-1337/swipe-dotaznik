import { NextIntlClientProvider } from "next-intl";
import { getMessages } from "next-intl/server";
import { notFound } from "next/navigation";
import { routing } from "@/i18n/routing";
import { Toaster } from "sonner";

export default async function LocaleLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;

  if (!routing.locales.includes(locale as "cs" | "en")) {
    notFound();
  }

  const messages = await getMessages();

  // Bez bliknutí (FOUC): synchronně nastaví tmavé pozadí na <html> dle uloženého
  // režimu ještě před prvním vykreslením. Admin a login čtou admin_theme (výchozí
  // dle OS), respondentský průchod respondent_theme (výchozí denní).
  const themeScript =
    "(function(){try{var p=location.pathname,a=p.indexOf('/admin')!==-1||p.indexOf('/login')!==-1,d;if(a){var s=localStorage.getItem('admin_theme');d=s==='night'||(!s&&window.matchMedia('(prefers-color-scheme: dark)').matches);}else{d=localStorage.getItem('respondent_theme')==='night';}if(d){document.documentElement.classList.add('night-preload');}}catch(e){}})();";

  return (
    // suppressHydrationWarning: inline skript přidá .night-preload na <html>
    // ještě před hydratací (kvůli FOUC), takže se třída na serveru a klientovi
    // liší. React tu odchylku na <html> má vědomě ignorovat.
    <html lang={locale} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body>
        <NextIntlClientProvider messages={messages}>
          {children}
          <Toaster position="top-right" richColors closeButton />
        </NextIntlClientProvider>
      </body>
    </html>
  );
}
