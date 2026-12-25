#!/usr/local/bin/perl
# Run AWStats to show the stats for some domain
use strict;
use warnings;
our (%text, %in, %config);

require './virtualmin-awstats-lib.pl';
&ReadParse();
$in{'config'} =~ s/\0.*$//g;
&can_domain($in{'config'}) || &error($text{'view_ecannot'});
# The report shows text that visitors of the site have sent. Do not let the
# theme insert it into Webmin's own page: an empty answer makes it open the
# address as a page of its own.
if ($ENV{'HTTP_X_REQUESTED_WITH'}) {
	print "Content-Type: text/html; charset=UTF-8\n";
	print "Cache-Control: private, no-store\n\n";
	exit;
	}
my $conf = &get_config($in{'config'});
my $prog = &find_value("WrapperScript", $conf);
$prog ||= "awstats.pl";
my $icons = &find_value("DirIcons", $conf);
my %icon_data;

$ENV{'SERVER_NAME'} = $in{'config'};
$ENV{'GATEWAY_INTERFACE'} = "CGI";
no strict "subs"; # XXX Lexical?
# The report shares Webmin's origin. Block scripts and use embedded icons
# so image requests cannot trigger actions in Webmin.
print "Content-Security-Policy: default-src 'none'; base-uri 'none'; ".
      "style-src 'unsafe-inline'; img-src data:; frame-src 'self'; ".
      "form-action 'self'\n";
print "Cache-Control: private, no-store\n";
&open_execute_command(AWSTATS, $config{'awstats'}, 1, 1);
# AWStats sends its own content type and may mark the report as public.
while (<AWSTATS>) {
	next if /^(Cache-Control|Expires|Last-Modified):/i;
	print;
	last if /^\r?\n$/;
	}
while(<AWSTATS>) {
	# Drop the StyleSheet link because reports only allow inline styles.
	next if m{^<link rel="stylesheet" href="[^"]*"\s*/?>\s*$}i;

	# Replace references to awstats.pl with links to this CGI
	s/$prog/view.cgi/g;
	if (!/view.cgi\?config=/) {
                if (/\&amp;/) {
                        s/view.cgi\?/view.cgi?config=$in{'config'}\&amp;/g ||
                          s/view.cgi/view.cgi?config=$in{'config'}/g;
                        }
                else {
                        s/view.cgi\?/view.cgi?config=$in{'config'}\&/g ||
                          s/view.cgi/view.cgi?config=$in{'config'}/g;
                        }
		}

	# Replace references to icons with the images themselves
	s/($icons(\/\S+\.(gif|png|jpg)))/&icon_data($2) || $1/ige;

	print;
	}
close(AWSTATS);
use strict "subs";

# icon_data(path)
# Returns an AWStats icon as a data: URL, or undef if there is no such icon
sub icon_data
{
my ($path) = @_;
if (!exists($icon_data{$path})) {
	my $file = "$config{'icons'}$path";
	my $data;
	if ($path !~ /\.\./ && -f $file) {
		$data = &encode_base64(&read_file_contents($file));
		$data =~ s/\s//g;
		$data = "data:".&guess_mime_type($path).";base64,".$data;
		}
	$icon_data{$path} = $data;
	}
return $icon_data{$path};
}
