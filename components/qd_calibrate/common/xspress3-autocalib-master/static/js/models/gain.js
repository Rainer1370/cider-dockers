define(['backbone'], function(Backbone) {

	return Backbone.Model.extend({
		idAttribute: 'gainid',
		url: '/server/gains',
	})



})