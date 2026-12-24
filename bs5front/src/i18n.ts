import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import Backend from "i18next-http-backend";
import LanguageDetector from "i18next-browser-languagedetector";

i18n
  .use(Backend)
  .use(initReactI18next)
  .use(LanguageDetector)
  .init({
    detection: {
      // react_base.html puts Django's LANGUAGE_CODE on #root
      order: [
        "htmlTag",
        "querystring",
        "cookie",
        "localStorage",
        "sessionStorage",
        "navigator",
      ],
      htmlTag: document.getElementById("root"),
    },
    fallbackLng: "en",
    interpolation: {
      escapeValue: false, // react already escapes
    },
    react: {
      useSuspense: false,
    },
    backend: {
      loadPath: "/static/celeryanalytics/i18n/{{lng}}/{{ns}}.json",
    },
  });

export default i18n;
