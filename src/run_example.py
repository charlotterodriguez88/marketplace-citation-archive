from .citation_service import collect_and_archive, from_environment


def main() -> None:
    citations = collect_and_archive(from_environment(), "seller assets, buyer updates, and order handoff")
    print(json_lines(citations))


def json_lines(citations) -> str:
    return "\n".join(f"{citation.title}: {citation.url}" for citation in citations)


if __name__ == "__main__":
    main()
