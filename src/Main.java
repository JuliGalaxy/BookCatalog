import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Scanner;

class Book {
    final int number;
    final String title;
    final String author;
    boolean loaned;

    Book(int number, String title, String author) {
        this.number = number;
        this.title = title;
        this.author = author;
    }
}

class Library {
    private final List<Book> books = new ArrayList<>();
    private final java.io.PrintWriter output;

    Library(java.io.PrintWriter output) {
        this.output = output;
    }

    void add(String title, String author) {
        Book book = new Book(books.size() + 1, title, author);
        books.add(book);
        output.println("ADDED " + book.number);
    }

    private boolean containsIgnoreCase(String text, String query) {
        for (int i = 0; i <= text.length() - query.length(); i++) {
            if (text.regionMatches(true, i, query, 0, query.length())) {
                return true;
            }
        }
        return false;
    }

    void find(String query) {
        boolean found = false;
        for (Book book : books) {
            if (containsIgnoreCase(book.author, query) || containsIgnoreCase(book.title, query)) {
                String status = book.loaned ? "LOANED" : "AVAILABLE";
                output.println(book.number + "|" + book.title + "|" + book.author + "|" + status);
                found = true;
            }
        }
        if (!found) {
            output.println("NOT_FOUND");
        }
    }

    void changeLoan(String numberText, boolean lend) {
        if (!numberText.matches("[1-9][0-9]*")) {
            output.println("INVALID_INPUT");
            return;
        }
        int number;
        try {
            number = Integer.parseInt(numberText);
        } catch (NumberFormatException exception) {
            output.println("INVALID_INPUT");
            return;
        }
        if (number > books.size()) {
            output.println("NOT_FOUND");
            return;
        }
        Book book = books.get(number - 1);
        if (book.loaned == lend) {
            output.println(lend ? "ALREADY_LOANED" : "ALREADY_AVAILABLE");
            return;
        }
        book.loaned = lend;
        output.println((lend ? "LENT " : "RETURNED ") + number);
    }
}

public class Main {
    private static String trimSpaces(String value) {
        return value.replaceAll("^ +| +$", "");
    }

    public static void main(String[] args) {
        java.io.Console terminal = System.console();
        java.io.PrintWriter output = terminal == null
                ? new java.io.PrintWriter(new java.io.OutputStreamWriter(System.out, StandardCharsets.UTF_8), true)
                : terminal.writer();
        Library library = new Library(output);
        Scanner console = terminal == null
                ? new Scanner(System.in, StandardCharsets.UTF_8)
                : new Scanner(terminal.reader());
        Scanner input = console;
        if (args.length > 0) {
            if (args.length != 2 || !args[0].equals("--catalog")) {
                System.err.println("Usage: java Main [--catalog path]");
                return;
            }
            try {
                input = new Scanner(java.nio.file.Path.of(args[1]), StandardCharsets.UTF_8);
            } catch (java.io.IOException | java.nio.file.InvalidPathException exception) {
                System.err.println("Cannot read catalog: " + args[1]);
                return;
            }
        }
        while (true) {
            if (!input.hasNextLine()) {
                if (input == console) {
                    break;
                }
                input.close();
                input = console;
                continue;
            }
            String[] fields = input.nextLine().split("\\|", -1);
            for (int i = 0; i < fields.length; i++) {
                fields[i] = trimSpaces(fields[i]);
            }
            String command = fields[0];
            if (command.isEmpty()) {
                output.println("INVALID_INPUT");
                continue;
            }
            int expected = switch (command) {
                case "add" -> 3;
                case "find", "lend", "return" -> 2;
                case "exit" -> 1;
                default -> 0;
            };
            if (expected == 0) {
                output.println("UNKNOWN_COMMAND");
                continue;
            }
            boolean valid = fields.length == expected;
            for (String field : fields) {
                valid &= !field.isEmpty();
            }
            if (!valid) {
                output.println("INVALID_INPUT");
                continue;
            }
            switch (command) {
                case "add" -> library.add(fields[1], fields[2]);
                case "find" -> library.find(fields[1]);
                case "lend" -> library.changeLoan(fields[1], true);
                case "return" -> library.changeLoan(fields[1], false);
                case "exit" -> { return; }
            }
        }
    }
}
