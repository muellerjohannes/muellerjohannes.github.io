# Run after the production build. Check the actual HTML that Pages will serve.
require 'nokogiri'
require 'pathname'
require 'uri'
require 'yaml'

root = Pathname.new(ARGV.fetch(0, '_site')).expand_path
abort "Missing build at #{root}" unless root.join('index.html').file?
pages = {}
root.glob('**/*.html').each do |path|
  pages[path] = Nokogiri::HTML(path.read, nil, 'UTF-8')
end

def check(ok, message)
  abort message unless ok
end

routes = YAML.load_file('_data/navigation.yml').fetch('main').map { |item| item.fetch('url') }
routes.each do |route|
  page = pages.fetch(root.join(route.delete_prefix('/'), 'index.html'))
  check(page.css('#menu a').map { |a| a['href'] } == routes, "Menu mismatch on #{route}")
  check(page.at_css('#menu [aria-current]')&.[]('href') == route, "Wrong section on #{route}")
  check(page.css('#profiles a').size == 5, "Missing profiles on #{route}")
end

pages.each do |path, page|
  check(page.css('#tools,#guides').empty?, "Preview controls leaked into #{path}")
  ids = page.css('[id]').map { |node| node['id'] }
  check(ids.uniq == ids, "Repeated id in #{path}")
  page.css('a[href],link[href],script[src],img[src]').each do |tag|
    link = tag['href'] || tag['src']
    next if link.match?(%r{\A(https?://|mailto:)})
    check(link.start_with?('/', '#') && !link.start_with?('//'), "Unexpected URL #{link} on #{path}")
    route, fragment = link.split('#', 2)
    target = route.empty? ? path : root.join(URI::DEFAULT_PARSER.unescape(route.delete_prefix('/')))
    target = target.join('index.html') if target.directory?
    check(target.file?, "Broken link to #{link} on #{path}")
    next if fragment.to_s.empty?
    check(pages.fetch(target).css('[id]').any? { |el| el['id'] == fragment }, "Missing anchor #{link}")
  end
end

home = pages.fetch(root.join('index.html'))
check(home.css('#news + ul > li').size == 5, 'Expected five announcements')
activities = pages.fetch(root.join('activities/index.html'))
check(activities.css('#categories a').map(&:text) == ['Talks', 'Posters', 'Organization', 'Reviewing', 'Other service'], 'Check Activities categories')
check(activities.css('main h2').size == 5, 'Unexpected activity section')
talks = File.read('_pages/activities.md').split('<!-- talks:begin -->').last.split('<!-- talks:end -->').first
check(activities.css('#talks + ul > li').size == talks.lines.count { |l| l.start_with?('* ') }, 'Missing talk')
papers = pages.fetch(root.join('publications/index.html')).css('.entries li')
check(papers.size == Dir['_publications/*.md'].size, 'Publication count mismatch')
papers.each do |paper|
  %w[a .byline .venue].each do |selector|
    check(!paper.at_css(selector)&.text.to_s.strip.empty?, "Missing #{selector} on #{paper.text}")
  end
end
%w[about/index.html about.html talks/index.html research/index.html 404.html sitemap.xml].each do |path|
  check(root.join(path).file?, "Missing #{path}")
end
root.glob('**/*').each do |file|
  next unless file.file?
  check(!file.basename.to_s.match?(/\Acv.*\.pdf\z|\.(typ|py|bib|yml|rb)\z/i), "Unexpected public file #{file}")
end
puts "Checked #{pages.size} HTML pages, #{papers.size} papers and all local links."
