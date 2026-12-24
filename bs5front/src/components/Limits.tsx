import { useQuery } from "@tanstack/react-query";
import Container from "react-bootstrap/Container";
import WorkerCard from "./Worker";
import Spinner from "react-bootstrap/Spinner";
import { useState } from "react";
import { useTranslation } from "react-i18next";

type GlobalLimit = {
  name: string;
  key: string;
  active: boolean;
  limited: boolean;
  value: string | null;
  expires_in: number | null;
};

function formatSeconds(seconds: number | null): string {
  if (seconds === null) return "-";
  if (seconds < 60) return `${seconds.toFixed(1)}s`;
  const m = Math.floor(seconds / 60);
  const s = Math.round(seconds % 60);
  return `${m}m ${s}s`;
}

export function LimitDivs() {
  const { t } = useTranslation();
  const [autoUpdate, setAutoUpdate] = useState(true);

  const { isPending, isFetching, error, data, refetch } = useQuery<GlobalLimit[]>({
    queryKey: ["limits"],
    queryFn: () =>
      fetch("/celery/api/celery/limits/").then((res) => res.json()),
    refetchOnWindowFocus: false,
    refetchInterval: autoUpdate ? 10000 : false,
  });

  if (error) return t("An error has occurred: {{message}}", { message: error.message });

  return (
    <>
      <h4 className="text-center">{t("Global Limits & Backoffs")}</h4>
      <p className="text-center mb-0">
        {isFetching ? (
          <Spinner className="mx-3" size="sm" animation="border" role="status">
            <span className="visually-hidden">{t("Loading...")}</span>
          </Spinner>
        ) : autoUpdate ? (
          <span
            onClick={() => {
              setAutoUpdate(!autoUpdate);
            }}
            className="btn btn-warning btn-sm"
          >
            <i className="fa-solid fa-x"></i> {t("Cancel Auto Refresh")}
          </span>
        ) : (
          <span>
            <span
              onClick={() => {
                setAutoUpdate(!autoUpdate);
              }}
              className="btn btn-success btn-sm mx-1"
            >
              <i className="fa-solid fa-arrows-spin"></i> {t("Auto Refresh")}
            </span>
            <span
              onClick={() => {
                refetch();
              }}
              className="btn btn-primary btn-sm mx-1"
            >
              <i className="fa fa-refresh" aria-hidden="true"></i>{" "}
              {t("Refresh")}
            </span>
          </span>
        )}
      </p>
      <Container
        fluid
        className="d-flex flex-row flex-wrap justify-content-center"
      >
        {isPending ? (
          <Spinner className="my-3" animation="border" role="status">
            <span className="visually-hidden">{t("Loading...")}</span>
          </Spinner>
        ) : (
          data?.map((limit) => (
            <WorkerCard
              key={limit.key}
              title={limit.name}
              cardVariant={limit.limited ? "danger" : "success"}
              texts={[
                [t("Status"), limit.limited ? t("Limited") : limit.active ? t("Tracking") : t("Clear")],
                [t("Value"), limit.value ?? "-"],
                [t("Expires In"), formatSeconds(limit.expires_in)],
                [t("Key"), limit.key],
              ]}
            />
          ))
        )}
      </Container>
    </>
  );
}
