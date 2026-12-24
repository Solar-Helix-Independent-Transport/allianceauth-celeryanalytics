import { useQuery } from "@tanstack/react-query";
import Container from "react-bootstrap/Container";
import QueueCard from "./Queue";
import Card from "react-bootstrap/Card";
import Spinner from "react-bootstrap/Spinner";
import { useState } from "react";
import { useTranslation } from "react-i18next";

export const QueueDivs = () => {
  const { t } = useTranslation();
  const [autoUpdate, setAutoUpdate] = useState(false);

  const { isPending, isFetching, error, data, refetch } = useQuery({
    queryKey: ["queues"],
    queryFn: () => fetch("/celery/api/celery/queue/").then((res) => res.json()),
    refetchOnWindowFocus: false,
    refetchInterval: autoUpdate ? 30000 : false,
  });

  if (error) return t("An error has occurred: {{message}}", { message: error.message });

  return (
    <>
      <h4 className="text-center">{t("Tasks in Queue")}</h4>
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
              <i
                onClick={() => {
                  refetch();
                }}
                className="fa fa-refresh"
                aria-hidden="true"
              ></i>{" "}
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
        ) : data?.length > 0 ? (
          data.map((val: any) => {
            return <QueueCard title={val.name} queues={val.queues} />;
          })
        ) : (
          <Card border={"info"} className="my-3">
            <Card.Body>
              <Card.Text>{t("All Queues Empty")}</Card.Text>
            </Card.Body>
          </Card>
        )}
      </Container>
    </>
  );
};
